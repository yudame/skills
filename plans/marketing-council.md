# Plan: marketing-council in the yudame plugin

## Request

Tom, 2026-12-03 06:24 UTC, team chat: copy and improve the `marketing-council` skill from `coreyhaines31/marketingskills` into the yudame plugin. Write it to this plugin's conventions and Yudame's voice (never over-sell, plain provable facts), reuse our skills where it overlaps (de-slop for the editorial pass, research for evidence), fix its weaknesses and say what each fix is, give it a trigger that does not collide with existing skills, run the repo's tests, merge to main.

## The original (upstream `7adb17f2dbb9dee22efa51a47478f24da0633c2a`, 2026-12-01)

- `SKILL.md`: convenes a simulated board of 12 named marketers (Godin, Ogilvy, Schwartz, Hopkins, Halbert, Brunson, Hormozi, Dunford, Sutherland, Sharp, Handley, Vaynerchuk). Three modes: quick take (1 advisor), council session (3-5, default), full council (12). Seats advisors by question type from a fit/dissenter table, always one dissenter. Each advisor writes 2-4 paragraphs from their dossier; then a disagreement map (conflict, trade-off, what would settle it) and a chair's synthesis (do, tripwire, execute-with handoffs). Grounding rules: labelled as simulation, no fabricated quotes, no invented endorsements, extra care for living people. Optional live research pass. Custom advisors from a template, saved in `.agents/advisors/`.
- `references/advisors/*.md`: 12 dossiers of about 4 KB each (lens, frameworks, documented positions with sources, signature questions, best for / blind spots, voice notes, key works).
- `references/advisor-template.md`: the dossier template; public figures need sources, private people's views come from the user.
- `evals/evals.json`: five prompts with assertions; nothing in this repo runs them.
- Depends on nothing else in that repo except a `product-marketing` context file and execution skills (positioning, copywriting, pricing, ads...) it hands off to.

License: MIT, "Copyright (c) 2025 Corey Haines". MIT requires the copyright and permission notice in all copies or substantial portions.

## Weaknesses and the fix for each

1. **All takes are written in one context, so they converge.** One model writes Ogilvy, then reads its own Ogilvy before writing Sharp, and the "disagreement" softens. Fix: in a council session or full council, each seated advisor's take is written by its own subagent that gets only the question, the user's context and that one dossier, never the other takes (the same independence `do-plan-critique` uses). The chair, in the main context, reads the returned takes and writes the disagreement map and synthesis. Harnesses without subagents (Pi) write the takes in sequence and the output says the takes were not independent. Quick take stays inline.
2. **Dossier lines with loose sources and quotation-marked paraphrase.** Examples seen: positions sourced as "repeated across her talks and podcast interviews", a statistic ("~90% of recent tech IPOs") with no source, signature questions set in quotation marks though they are paraphrases. That conflicts with the skill's own no-fabricated-quotes rule and with plain provable facts. Fix: an audit pass over all 12 dossiers (below).
3. **Handoffs to skills this plugin does not have** (positioning, copywriting, pricing, ads, ab-testing, deep-research, watch-video, last30days). Fix: hand off to what exists here: the research skill for the live research pass and any claim that needs evidence, plain web search for one fact, the de-slop skill for any copy the council drafts or reviews and for the report when it leaves the conversation, the present skill for a deck, the writing skill for a message. One line notes that execution skills from the upstream plugin apply if installed, by plain name.
4. **No evidence discipline about the user's own business.** The synthesis recommends with no record of which facts about the business were given, seen, or guessed. Fix: the question block lists the facts the council worked from, each tagged observed (seen in a document, number or page), reported (the user said so) or assumed; the synthesis names which assumption it rests on most; each "what would settle it" is a concrete test with its rough cost, time and the signal that decides it.
5. **Over-sell risk in proposed copy.** Direct-response voices (Halbert, Brunson, Hormozi) push toward urgency and big promises. Fix: any copy the council proposes keeps only claims the user can prove, names each claim's proof, and flags unprovable claims in the user's own copy; such copy goes through the de-slop skill before use. Advisors still argue in their own register; the chair's synthesis is written plain: no superlatives, no hype, confidence stated once.
6. **Context file convention.** Upstream reads `.agents/product-marketing.md` from its own plugin. Fix: read `.claude/skill-context/marketing-council.md` (this repo's convention, README "Who the user is"), then `.agents/product-marketing.md` if present, then what the caller gave or the project holds (README, positioning doc, landing page); ask only for what is still missing, one question at a time.
7. **Unused evals and version field.** `evals/evals.json` has no runner here and `metadata.version` contradicts this repo's version-per-commit. Fix: drop both; the five eval prompts become this plan's acceptance cases.

Kept as they are: the bench, the modes, the seating table and dissenter rule, the grounding rules, the simulation label, living-person care, the custom advisor flow and template (path `.agents/advisors/` kept), the anti-patterns.

## What gets built

- `plugins/yudame/skills/marketing-council/SKILL.md`: rewritten in this plugin's style (goal line first, outcomes with reasons, other skills named in plain words, no `/yudame:` invocations), with fixes 1 and 3-7. Ends with an "Origin" section: adapted from `skills/marketing-council` in `coreyhaines31/marketingskills` at the commit above, MIT, see `LICENSE`, and a one-line list of what changed.
- `plugins/yudame/skills/marketing-council/LICENSE`: the upstream MIT text verbatim, with Corey Haines's copyright line, plus one line above it naming the source repo, path and commit. (This repo has no license of its own, so the notice lives with the copied material.)
- `references/advisors/*.md` (12) and `references/advisor-template.md`: copied, then audited (fix 2). For each dossier: every framework and position names a specific source (title and year, or outlet and piece and date). A line whose source is vague gets one web search; pinned, it cites it; not pinned, it is reworded to what a source supports or removed. Statistics without a source go. Quotation marks stay only on wording found verbatim in a named source; signature questions become unquoted paraphrase. Any claim about a future or recent edition or event is checked or removed. If removal leaves a dossier without a contrarian position, find a sourced one. The template gains the sourcing rule. The audit may run as one subagent per dossier.
- Description (trigger), under 1024 characters, written to avoid the research, de-slop, writing and present triggers:
  > Convene a simulated board of named marketing thinkers (Ogilvy, Godin, Dunford, Sharp, Hormozi and others) on one marketing decision: each seated advisor argues from their published frameworks in an independent take, then a map of where they disagree and a plain recommendation with the test that would settle it. Use for 'ask the marketing council', 'what would Ogilvy say about this', or pressure-testing a positioning, pricing, launch, channel or copy decision before committing. Not for editing a draft (de-slop), gathering evidence (research), or writing the copy itself.
- `tests/check_council.py`: every advisor the bench table links exists and every file in `references/advisors/` is in the table; each dossier has the template's six sections; `LICENSE` holds the MIT permission notice and the Corey Haines copyright line. These assert the skill's documented structure and the license term; they are tests, not gates.
- `README.md`: `marketing-council` in the yudame "What's here" list; `check_council.py` in the test line.

## Out of scope

- No change to any other skill's behaviour. At most a cross-reference line in the research or de-slop README text; none planned.
- No new advisors, no change to the bench's make-up (it is US and consumer/direct-response heavy; noted for Tom, not changed).
- No agent file; the per-advisor subagents are general subagents briefed by the skill.
- No eval runner.
- Not run on a real Yudame or client marketing question.

## Acceptance (manual, from the upstream evals)

The build runs one council session end to end on a made-up case, upstream eval 1 ("B2B SaaS about to cut its price 40% to compete with a cheaper rival"), and keeps the output in the workspace outside git. It shows: the simulation label; 3-5 seats including a dissenter; takes from separate subagents; the facts list with observed/reported/assumed tags; a disagreement map with a test per conflict; a plain synthesis; no unsourced quotation. The other four upstream evals (Ogilvy quick take, a request for validation, a private custom advisor, a recency question) are read against the final SKILL.md by the reviewer, not run.

## Tests run before merge

`python3 tests/check_skills.py`, `python3 tests/check_council.py`, and the rest of `tests/` as the README lists them (`check_install.sh`, `check_tts.py`, `check_tts_engine.py`, `check_present.py`, `check_ask.py`, `check_email.py`, `check_writing.py`), all passing; `check_skills.py` also confirms the name is unique.

## Public repository

`yudame/skills` is public. The commit carries no client or business details. Corey Haines's name appears because the MIT license requires the copyright notice; the advisors are public figures discussed through their published work.

## Stakes

A public skill every teammate's agent and Valor load, which puts views in the mouths of real, mostly living people under Yudame's name; a misattribution or a trigger that steals research or de-slop calls is the cost. Reversible by a revert. Critique rounds 0, review rounds 1.

No governance is added: no check, gate, hook, validator or approval step. `check_council.py` is a test of documented structure.

## Revised after build (Tom, 2026-12-03)

Tom's direction after the first build moved the trigger from convening a named council to the plain marketing ask ("improve our ads", "how should we price this"). The shipped skill picks the advisors itself, sized to the stakes, and never seats the whole bench; the quick take / council session / full council modes and the description quoted under "What gets built" are superseded. The advisors' independent takes are working notes, not shown unless asked for; the answer is a recommendation, ranked concrete changes, where the thinking splits with the cheapest test, and the tagged facts. `check_council.py` also checks the trigger and the answer template. `SKILL.md` is the current text.
