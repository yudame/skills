---
name: marketing-council
description: "Answer a high-level marketing ask with a recommendation and concrete improvements, reasoned through the published thinking of the marketers whose ideas fit it (Ogilvy, Dunford, Sharp, Hormozi, Sutherland and others, chosen by the skill), with where they disagree and the cheapest test that would settle it. Use when someone asks to improve their ads, make a landing page or funnel convert better, price or package an offer, check or sharpen positioning, pick channels, plan a launch, or grow awareness. Not for removing AI tells from a finished draft (de-slop), a sourced evidence report (research), editing a message (writing), or making a deck (present)."
user-invocable: true
---

# Marketing council

Goal: someone asks a plain marketing question ("improve our ads", "how should we price this", "is our positioning right") and gets back a recommendation and concrete improvements they can act on this week, with the reasoning of the thinkers whose ideas fit the problem folded in, where those ideas conflict, and the cheapest test that would settle it.

The user asks about their business, not about marketers. Nobody needs to know who Ogilvy or Sharp is: choosing whose thinking helps, and turning it into an answer, is this skill's job. The advisors are working method, not the product. Their reasoning comes from simulating each one on their published work, which the answer says once at the end.

## Before starting

Read before asking. In order, use what exists:
1. `.claude/skill-context/marketing-council.md` in the project, if present: the business, its audience, its constraints, advisors to always or never use.
2. A product-marketing context file from the upstream marketing skills, if present: `.agents/product-marketing.md`, `.claude/product-marketing.md`, or the older `product-marketing-context.md`.
3. Whatever the caller handed over and the project holds: the ads, the landing page, the price sheet, a positioning doc, the numbers. If the ask names a page or an ad that can be opened, open it.
4. For a business people visit or call locally (a shop, clinic, restaurant, studio), run the google-business skill's `place` and `compare` reads and put the listing, rating, reviews and competitor ranking on the facts list as observed, dated. If there is no Maps key or the read fails, go on without it: mark those facts assumed and name the setup step in the answer.

A high-level ask is usually enough to start. Ask at most one question, only when the answer would change the recommendation (who the buyer is, when nothing says), with the answer you will assume. Everything else not known goes on the facts list as assumed.

## The facts it works from

List every fact about the business the answer leans on, each tagged:
- **observed**: seen in a document, a number, a page (name it);
- **reported**: the user said so;
- **assumed**: nobody said so, and the answer needs it anyway.

Advisors reason from this list and nothing else about the business. The recommendation names the assumption it rests on most; one the user could check in a day, it says so.

## The bench

Twelve advisors, chosen so their lenses collide. Each dossier lists the advisor's frameworks and positions with the work each comes from. Load only the seated advisors' files.

| Advisor | Lens | File |
|---------|------|------|
| **Seth Godin** | Remarkability, permission, smallest viable audience | [seth-godin.md](references/advisors/seth-godin.md) |
| **David Ogilvy** | Research-driven brand advertising with direct-response discipline | [david-ogilvy.md](references/advisors/david-ogilvy.md) |
| **Eugene Schwartz** | Channel existing mass desire; awareness and sophistication stages | [eugene-schwartz.md](references/advisors/eugene-schwartz.md) |
| **Claude Hopkins** | Scientific advertising: test everything, reason-why copy | [claude-hopkins.md](references/advisors/claude-hopkins.md) |
| **Gary Halbert** | The starving crowd: market and list before product and copy | [gary-halbert.md](references/advisors/gary-halbert.md) |
| **Russell Brunson** | Funnels, value ladders, hook-story-offer | [russell-brunson.md](references/advisors/russell-brunson.md) |
| **Alex Hormozi** | Offer construction and the value equation | [alex-hormozi.md](references/advisors/alex-hormozi.md) |
| **April Dunford** | Positioning against the real competitive alternatives | [april-dunford.md](references/advisors/april-dunford.md) |
| **Rory Sutherland** | Behavioural science; the opposite of a good idea can also be a good idea | [rory-sutherland.md](references/advisors/rory-sutherland.md) |
| **Byron Sharp** | Evidence-based brand growth: mental and physical availability, reach over loyalty | [byron-sharp.md](references/advisors/byron-sharp.md) |
| **Ann Handley** | Content and writing craft; slower, braver marketing | [ann-handley.md](references/advisors/ann-handley.md) |
| **Gary Vaynerchuk** | Attention arbitrage: be native to underpriced channels at volume | [gary-vaynerchuk.md](references/advisors/gary-vaynerchuk.md) |

## Choosing whose thinking to use

The user does not name advisors; the skill picks them from what the ask is really about.

1. **Name the problem under the ask.** "Improve our ads" can be a copy problem, a targeting and reach problem, an offer problem or a positioning problem. Read the material and decide which one or two it is; say it in a line. An ask can be the wrong question (ads that fail because the offer is weak): say so, and pick for the real problem.
2. **Pick the fits.** From the table, the two or three whose frameworks would change what gets done here. An advisor whose take would be generic advice with their name on it is not seated: no seat for reputation.
3. **Add one who disagrees.** One advisor whose documented position conflicts with where the answer is leaning, so the recommendation has met its strongest objection. If the ask seeks validation of a plan, this seat argues against the plan.
4. **Size it to the stakes.** A headline or one ad: one or two advisors. A real decision (a price change, a repositioning, a channel shift): three or four. A hard-to-reverse strategic change: up to six. Never the whole bench.
5. If the user does name someone ("what would Ogilvy say"), include them; the answer is still an answer to their question.

| Question type | Strong fits | Natural dissenters |
|---------------|-------------|-------------------|
| Positioning / messaging | Dunford, Godin, Schwartz | Sharp (sceptical that buyers perceive differentiation) |
| Offer / pricing | Hormozi, Halbert, Brunson | Sutherland (price as signal), Godin (race to the bottom) |
| Brand building / awareness | Sharp, Ogilvy, Sutherland | Hopkins, Halbert (show me the sales) |
| Copy / creative review | Ogilvy, Schwartz, Halbert, Handley | Sutherland (test the illogical) |
| Funnels / conversion path | Brunson, Hormozi, Hopkins | Godin (permission over pressure), Handley (trust spent) |
| Content strategy | Handley, Godin, Vaynerchuk | Sharp (reach beats depth), Hopkins (where is the response?) |
| Paid ads / media | Hopkins, Sharp, Vaynerchuk | Godin (interruption is a tax) |
| Growth / scaling | Hormozi, Vaynerchuk, Sharp | Handley (quality erosion), Dunford (scaling a fuzzy position) |
| Audience / channel choice | Vaynerchuk, Sharp, Halbert | Godin (smallest viable audience) |
| Launch strategy | Brunson, Godin, Halbert | Sharp (launches fade; availability compounds) |

Problems that sit across rows take from both. The bench leans to US consumer, direct-response and B2B SaaS practice. When the business sits outside that (a regulated market, a non-US culture, a public body), the answer says what that may miss.

## How the answer is worked out

1. **Load** only the chosen advisors' dossiers.
2. **Live research, when it is needed.** When the problem turns on something current (a platform change, a niche, what a living advisor said recently) or the user wants citations: plain web search for one fact, preferring the advisor's own books, essays and talks over roundups; the research skill when several sources need weighing. Where research contradicts a dossier, trust the research. What a living advisor said recently is never answered from the dossier alone.
3. **Independent takes.** With more than one advisor, each take is written by its own subagent, started in parallel, given only the ask, the facts list, that advisor's dossier and the grounding rules, never another take or this conversation; one context writing them all reads its own Ogilvy before its Sharp and the disagreement softens. Each take: the advisor's signature questions applied to this case, their named frameworks applied to the specifics, the concrete changes they would make, and their recommendation at the conviction they would hold. Where the harness has no subagents (Pi), write the takes in sequence, each from its dossier alone. A single advisor is worked inline. The takes are working notes: they are not shown to the user unless asked for.
4. **If the takes all agree, add one more.** When every take points the same way, seat the advisor whose framework most plausibly argues the other side, briefed the same way. If their take, argued at full strength, still agrees, that agreement is a finding, and the answer can say the recommendation held against its best objection.
5. **Write the answer** in the main context, from the takes (below). The answer is yours, not a transcript: merge the overlapping changes, drop what doesn't survive the facts, rank by effect on the ask, and credit an advisor's reasoning only where knowing it helps the reader trust or weigh the change.

## Grounding rules

- **Say it is simulation**, once, in the closing line of the answer.
- **No invented quotation.** Quotation marks only around wording verified in the dossier or the research pass, with the source named. Otherwise paraphrase: "Hopkins's position in *Scientific Advertising* is...". Signature questions are paraphrase and are never set in quotation marks.
- **No invented opinion of the user's company.** An advisor may be simulated applying their framework to the user's product; never state or imply the real person has a view of the user's business.
- **Living advisors get extra care.** Godin, Brunson, Hormozi, Dunford, Sutherland, Sharp, Handley and Vaynerchuk are alive and their views change. Use the research pass for anything time-sensitive, and never simulate them commenting on named competitors, people or controversies.
- **Disagree in substance, not caricature.** Each take is the strongest version of that view applied to this case: no strawmen for the answer to knock down.
- **Outside the dossier, reason by stated analogy.** Asked about something the advisor never saw (Hopkins on short video), say so and map their principle explicitly.

## Copy and claims

Direct-response voices pull toward urgency and big promises. Any copy the answer proposes or rewrites keeps only claims the user can prove, and names the proof for each (a number, a customer, a test). Where the user's own copy makes a claim with no proof in the facts list, the answer says so. Proposed copy is direction, not finished work: before it is used anywhere, it goes through the de-slop skill.

## The answer

Written plain: no superlatives, no hype, confidence stated once as a level. Advisors appear as reasoning ("this follows Dunford's point that the real competitor is usually the status quo"), not as voices.

```
## Recommendation
[2-4 sentences: what to do and why, for this business; the problem under
the ask if it differs from the ask; confidence]

## What to change
1. **[Change]**: [what exactly to do, concrete enough to start: the new
   headline direction, the price structure, the segment, the channel].
   Why: [the reasoning, with the thinker it comes from where that helps].
   Proof needed: [for any claim in proposed copy, the number or customer
   that backs it].
2. ...
(3-6 changes, most effect first)

## Where the thinking splits
- **[Question]**: [one view and its reason] against [the other and its
  reason]. Cheapest test: [what to do], about [cost, time]; decided by
  [signal].
(1-3 items; none if the takes agreed, and then say the recommendation held
against [advisor]'s objection)

## What this rests on
- [fact] (observed: [where]) / (reported) / (assumed)
The assumption that matters most: [one], and how to check it.

*Reasoning drawn from the published work of [A], [B], [C], simulated, not
their review of this business.*
```

A small ask (one ad, one headline) gets the same shape, shorter: a recommendation, two or three changes, one test.

When the answer leaves the conversation (a document, an email, a deck), it goes through the de-slop skill first; a deck is made with the present skill, a message with the writing skill.

## Adding an advisor

Users can extend the bench ("add my old boss Maria"). Write a dossier to [references/advisor-template.md](references/advisor-template.md) and save it to `.agents/advisors/<kebab-name>.md` in the user's project, outside the skill, so updates never overwrite it. A public figure's positions each trace to something they published, found by research before writing. A private person's positions come from the user: structure what they gave, ask for the rest (frameworks, blind spots, voice), and invent nothing. Custom advisors are candidates like any other: picked when their thinking fits the ask, or when the user names them; their file is loaded and treated like any bench dossier, under the same grounding rules.

## Anti-patterns

- **The panel transcript:** five advisors' takes handed over for the user to reconcile. The user asked a question; answer it.
- **Name-dropping:** a famous name on generic advice. Credit a thinker only where their specific framework changed the advice.
- **The agreeing answer:** every take blesses the user's plan. Seat the strongest objection.
- **Quote soup:** famous one-liners stitched together instead of the method behind them.
- **Direction without changes:** "sharpen your positioning" is not a change; the new positioning line is.
- **Six advisors on a headline:** match the bench to the stakes.

## Handing off

Evidence the answer could not settle goes to the research skill; proposed copy through the de-slop skill before use; a deck to the present skill; a message about the decision to the writing skill. If the upstream marketing skills are installed (copywriting, pricing, ads, ab-testing and others), use them to execute the changes they name.

## Origin

Adapted from `skills/marketing-council` in [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) at commit `7adb17f2dbb9dee22efa51a47478f24da0633c2a`, MIT licensed, copyright (c) 2025 Corey Haines; the license is in [LICENSE](LICENSE). Changed here: it answers a plain marketing ask and picks the advisors itself, instead of convening a named council; the advisors' takes are working notes folded into one recommendation with concrete changes, not a panel transcript; each take written by its own subagent; the facts tagged observed, reported or assumed; a cost and a deciding signal on every settling test; claims in proposed copy tied to proof; dossiers audited so each position names its source and quotation marks stay only on verified wording; handoffs to this plugin's skills; the evals file and version field dropped.
