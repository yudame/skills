---
name: marketing-council
description: "Convene a simulated board of named marketing thinkers (Ogilvy, Godin, Dunford, Sharp, Hormozi and others) on one marketing decision: each seated advisor argues from their published frameworks in an independent take, then a map of where they disagree and a plain recommendation with the test that would settle it. Use for 'ask the marketing council', 'what would Ogilvy say about this', or pressure-testing a positioning, pricing, launch, channel or copy decision before committing. Not for editing a draft (de-slop), gathering evidence (research), or writing the copy itself."
user-invocable: true
---

# Marketing council

Goal: before someone commits to a marketing decision, they see the strongest conflicting cases for it and against it, each grounded in what a real thinker published, the trade-off underneath each conflict, and the cheapest test that would settle it.

The value is the disagreement. The bench is built from thinkers whose lenses collide, so the user sees the real trade-offs instead of one confident answer. This is persona simulation, not the real people: every take is built from the advisor's published work, and the output says so.

## Before starting

Read before asking. In order, use what exists:
1. `.claude/skill-context/marketing-council.md` in the project, if present: the business, its audience, its constraints, advisors to always or never seat.
2. A product-marketing context file from the upstream marketing skills, if present: `.agents/product-marketing.md`, `.claude/product-marketing.md`, or the older `product-marketing-context.md`.
3. Whatever the caller handed over and the project holds: a README, a positioning doc, the landing page, the draft under review, the numbers.

Then ask only for what is still missing, one question at a time, each with the answer you will assume if the user leaves it open:
- **The decision.** What is the council reviewing: a strategy, a page, a price change, a launch, a rebrand, a channel?
- **The stakes.** What happens if it goes well or badly, and what has already been tried?
- **The mode.** Quick take, council session, or full council. Default: council session.

## The facts the council works from

List every fact about the user's business the takes will lean on, each tagged:
- **observed**: seen in a document, a number, a page (name it);
- **reported**: the user said so;
- **assumed**: nobody said so, and the takes need it anyway.

Advisors reason from this list and nothing else about the business. The synthesis names the assumption it rests on most. A recommendation built on an assumption the user could check in a day says so.

## Session modes

| Mode | Seats | When |
|------|-------|------|
| **Quick take** | 1 named advisor | "What would Ogilvy say about this headline?" |
| **Council session** (default) | 3-5 | A real decision that benefits from conflicting lenses |
| **Full council** | All 12 | A major, hard-to-reverse strategic decision; offer it only when the stakes justify a long read |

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

## Seating the council

Seat 3-5 for a council session:
1. Two or three whose lens fits the question type (table below).
2. At least one dissenter: an advisor whose documented position conflicts with where the question is leaning. A council that agrees is a mirror, not a board. If the user asks the council to validate a plan, seat the strongest dissent and say plainly that validation is not what a council is for.
3. Honour explicit requests ("put Hormozi and Godin on this").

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

The bench leans to US consumer, direct-response and B2B SaaS practice. When the question sits outside that (a regulated market, a non-US culture, a public body), say in the seating line what the bench is likely to miss.

## Session protocol

1. **Seat and load.** Pick the seats, read only their dossiers.
2. **Live research, when it is needed.** When the topic is specific (a niche, a platform change, a recent statement) or the user wants citations, look beyond the dossiers. One fact or one advisor's recent statement: plain web search, preferring the advisor's own books, essays, newsletters and talks over roundups. A question that needs several sources weighed (does the evidence back Sharp's claim in this category?): run the research skill. Cite what is found in the take. Where research contradicts a dossier, trust the research and say so. A question about what a living advisor said recently is never answered from the dossier alone; with no research available, say the position cannot be attributed without a source.
3. **Independent takes.** In a council session or full council, each seated advisor's take is written by its own subagent, started in parallel. Each gets only the decision, the facts list, that advisor's dossier, this section's take rules and the grounding rules, never another advisor's take or this conversation. One context writing every take reads its own Ogilvy before writing its Sharp, and the disagreement softens; separate contexts keep each view at full strength. Where the harness has no subagents (Pi), write the takes in sequence, each from its dossier alone, and say in the seating line that the takes were not written independently. A quick take is written inline.

   Each take, 2-4 paragraphs:
   - opens with the advisor's signature questions applied to this case;
   - applies their named frameworks to the specifics, never generic advice with a name attached (a take that survives with the name swapped is not a take);
   - ends with their recommendation, at the conviction they would actually hold, and a one-sentence bottom line;
   - is written in their register per the voice notes, with no invented quotation.
4. **If the takes agree, re-seat once.** The dissenter in step 2 is picked against the user's lean, but the bench can still land on one answer, often against the user. When every bottom line points the same way, seat one more advisor whose framework most plausibly supports the other side, briefed the same way, and say in the seating line that they were added. If their take, argued at full strength, still lands with the others, say so: agreement that survived a dissenter is a finding, not a mirror.
5. **The disagreement map.** The chair, in the main context, reads the returned takes and names 2-4 genuine conflicts. For each: who says what and from which framework, the trade-off underneath (Sharp against Godin here is reach against resonance: which constraint binds this business?), and the test that would settle it: what to do, roughly what it costs and how long it takes, and the signal that decides it.
6. **Chair's synthesis.** The recommendation that fits this user's stage, category and constraints; the assumption it rests on most; which advisor's warning to keep as a tripwire and the signal to watch; two to four next steps. Written plain: the advisors argue in their own register, the chair does not. No superlatives, no hype, confidence stated once as a level.

## Grounding rules

- **Label it simulation**, once, at the top.
- **No invented quotation.** Quotation marks only around wording verified in the dossier or the research pass, with the source named. Otherwise paraphrase: "Hopkins's position in *Scientific Advertising* is...". Signature questions are paraphrase and are never set in quotation marks.
- **No invented opinion of the user's company.** An advisor may be simulated applying their framework to the user's product; never state or imply the real person has a view of the user's business.
- **Living advisors get extra care.** Godin, Brunson, Hormozi, Dunford, Sutherland, Sharp, Handley and Vaynerchuk are alive and their views change. Use the research pass for anything time-sensitive, and never simulate them commenting on named competitors, people or controversies.
- **Disagree in substance, not caricature.** Each take is the strongest version of that view applied to this case: no strawmen for the synthesis to knock down.
- **Outside the dossier, reason by stated analogy.** Asked about something the advisor never saw (Hopkins on short video), say so and map their principle explicitly.

## Copy and claims

Direct-response voices pull toward urgency and big promises. Any copy the council proposes or rewrites keeps only claims the user can prove, and names the proof for each (a number, a customer, a test). Where the user's own copy makes a claim with no proof in the facts list, the takes say so. Proposed copy is direction, not finished work: before it is used anywhere, it goes through the de-slop skill.

## Output

```
> Simulated council: each take is built from the advisor's published
> frameworks and positions, not their actual review.

## The decision
[1-2 sentences, and what is at stake]

**Working from:**
- [fact] (observed: [where])
- [fact] (reported)
- [fact] (assumed)

## Seated: [A], [B], [C] ([mode])
[One line on why this bench and who the dissenter is; whether the takes
were written independently; what the bench may miss, if anything]

---

### [A]: [their lens, 3-5 words]
[2-4 paragraphs]
**Bottom line:** [one sentence]

### [B]: ...

---

## Where the council disagrees
1. **[Conflict]**: [A] says X because [framework]; [B] says Y because
   [framework]. The trade-off: [tension]. What would settle it: [test],
   about [cost, time]; decided by [signal].

## Chair's synthesis
[Recommendation for this user's stage and constraints, and the
assumption it rests on most]
- **Do:** [2-4 next steps]
- **Tripwire:** [whose warning, and the signal to watch]
```

A quick take keeps the label, the decision, the working facts, the one take and a short "what would settle it"; no disagreement map.

When the council's output leaves the conversation (a document, an email, a deck), it goes through the de-slop skill first; a deck is made with the present skill, a message with the writing skill.

## Adding an advisor

Users can extend the bench ("add my old boss Maria"). Write a dossier to [references/advisor-template.md](references/advisor-template.md) and save it to `.agents/advisors/<kebab-name>.md` in the user's project, outside the skill, so updates never overwrite it. A public figure's positions each trace to something they published, found by research before writing. A private person's positions come from the user: structure what they gave, ask for the rest (frameworks, blind spots, voice), and invent nothing. To seat one, name them when convening; their file is loaded and treated like any bench dossier, under the same grounding rules.

## Anti-patterns

- **The agreeing council:** every take blesses the existing plan. Re-seat with a real dissenter.
- **Name-flavoured generic advice:** anchor each take in that advisor's frameworks.
- **Quote soup:** famous one-liners stitched together instead of the method behind them.
- **Council for execution work:** the council sets direction; it does not write the landing page.
- **Twelve advisors on a headline:** match the bench to the stakes.

## Handing off

Once direction is set: evidence the council could not settle goes to the research skill; copy goes through the de-slop skill; a deck to the present skill; a message about the decision to the writing skill. If the upstream marketing skills are installed (positioning, copywriting, pricing, ads, ab-testing and others), use them for the execution work they name.

## Origin

Adapted from `skills/marketing-council` in [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) at commit `7adb17f2dbb9dee22efa51a47478f24da0633c2a`, MIT licensed, copyright (c) 2025 Corey Haines; the license is in [LICENSE](LICENSE). Changed here: each take written by its own subagent; the facts the council works from tagged observed, reported or assumed; a cost and a deciding signal on every settling test; claims in proposed copy tied to proof; dossiers audited so each position names its source and quotation marks stay only on verified wording; handoffs to this plugin's skills; the evals file and version field dropped.
