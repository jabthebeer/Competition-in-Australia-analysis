# Plan: re-evaluating Legislative levers under framework version 2.0

*15 November 2026. Drafted by Claude Code on the legislation branch (`claude/pensive-bell-wgm7ks`) for the owner. The owner made the 5 decisions on 15 November 2026 (section 4; DECISIONS E-170). Phase 2's sorting is done ([rules and changes](levers_rules_and_changes.md)); the rest is not yet built. Figures were computed on 15 November 2026 from `main` at PR [#33](https://github.com/jabthebeer/Competition-in-Australia-analysis/pull/33), using the levers page's own data (`build_payload` in `alicia/src/alicia/menu/explorer.py`).*

## 1. What version 2.0 already did

The website session adopted framework version 2.0 on 14 November 2026 (DECISIONS E-184, E-185; [plan](plan_policy_tool.md)).

- **Severity:** each rule is scored from its coded kind, when it bites and whom it binds.
- **Exposure:** the businesses each rule reaches, counted from ABS data.
- **Impact classes:** 4 of them.
- **Evidence steps:** law named, law quoted, coded, counted.
- **Rules and changes:** each item is a rule or a change.
- **Purpose:** each regime has one.

It coded the 102 laws and policies that apply today and weigh on productivity in `regulation-register/rule-coding.json`. The marks are unchanged and stay at version 1.0.

So the levers page already ranks rules under version 2.0. Re-evaluating them means checking and completing what that first pass drafted, not starting again.

## 2. Where the register items stand

| Measure | Count | Gap |
|---|---|---|
| Register items | 255 | |
| Rules: existing settings | 55 | |
| Rules: reforms in force that added a restriction | 47 | Marked against what they replaced, not against no rule (the version 1.0 counterfactual), so some marks may capture only the increase |
| Rules: non-legislative barriers | 7 | No law to code; classed from their marks |
| Changes (reforms not counted as rules) | 144 | **127 link to no rule**, so they cannot sit under one |
| No longer in force | 2 | |
| Rules coded | 102 of 102 laws | Coded from each item's own summary, not from quoted law; not yet checked |
| Rules with the "law quoted" step | 0 of 109 | The page sets it to false for every register item: items hold no quote of their obligation |
| Laws with a link to the official register | 97 of 248 | **151 laws have none** (79 of them rules), most of them state laws |
| Rules with no regime, so no purpose | 19 | 7 state transfer duties, 7 insurance duties, foreign investment screening, Australia Post's reserved services, sustainability reporting, the Port of Melbourne lease, non-compete clauses |
| Rules naming industries only by division, or none | 16 and 12 | Exposure is coarse or economy-wide by default |
| Rules counted as an upper bound ("up to") | 28 | They bind only businesses doing an activity |
| Requirements citing the same Act as an item they don't name | 29 | Some are probably the same rule listed twice among the biggest barriers |
| Impact classes of register-item rules | 1 Severe, 10 Major (wide), 50 Major (narrow), 48 Minor | Of the 61 Severe or Major, the marks' confidence is high for 8, medium for 41, low for 12 |

Requirements (537) are in better shape. All are coded in their own files and 398 are quoted word for word. 49 are not classed because their marks add to zero.

## 3. Phases

Each phase ends in a pull request, with `alicia validate`, `pytest` and `ruff` passing after a merge from `main` ([before you push](notes_for_other_branches.md)). Decision rows take E-170 to E-179 (this branch's share of E-162 to E-179).

### Who does what

| Party | Work |
|---|---|
| This branch | Records, requirements, families, regimes and bodies |
| Website session | Schema, `severity.py`, the pages and the format of `rule-coding.json` |
| Owner | The decisions in section 4 |

| # | Phase | Who | Scope | Depends on |
|---|---|---|---|---|
| 1 | Settle the method | Owner | The 5 decisions in section 4 | Done (15 November 2026) |
| 2 | Put every change under its rule | This branch; one field from the website session | 144 changes, 47 reform rules | Sorted; waits on the field |
| 3 | Quote and check each rule's coding | This branch; one change from the website session | 102 coded rules; 151 law links | Batches 1 and 2 done; blocked, deferred and policy items remain |
| 4 | Count each rule once, and give it a regime | This branch | 29 candidate pairs; 19 rules | Alongside 2 and 3 |
| 5 | Sharpen exposure | This branch | 28 coarse rules; 28 upper bounds | 3 |
| 6 | Fill gaps where version 2 scores highest | This branch, with the state branches | Caps, exclusive rights, bans, ownership limits, price controls | 3 |
| 7 | Re-mark, review and publish | This branch; owner's spot check | Only what phases 2 to 6 changed | Each phase |
| 8 | Cost each licence | This branch; fields and pages from the website session | Fees and staff time at entry and renewal; a pilot of 3 licence families in 8 jurisdictions, then the other licences | In progress (decided 16 November 2026). Phases 2 to 7 paused until it is done |

### Phase 2. Put every change under its rule

**Sort each of the 144 changes into one of 3 cases:**

1. It changed a rule already in the register (a setting, a requirement or a reform rule). Link it.
2. It changed a rule that applies today but is not in the register. Add that rule as an existing setting if it weighs on productivity, with marks against the same market without it. Otherwise record why not.
3. It removed a rule outright. It has no rule to sit under, so it stays in the history as a rule removed.

**Sort each of the 47 reforms counted as rules:**

- **It created the restriction.** Its marks are already against no rule, so they stand.
- **It tightened a restriction that was already there.** Its marks capture only the increase, and decision 1 applies.

Check these first, without assuming the answer:

- the 8 adoptions of the 2022 building code;
- the 8 transfers to the NDIS Commission;
- coastal trading (2012);
- the pharmacy location rules (2018);
- Queensland pharmacy ownership (2025);
- the vaping reforms (2024).

**Output and check:**

- **Output:** each change linked to its rule, or marked as removing one.
- **Check:** a test that every change does one or the other.
- **Today's links:** only families and a requirement's `records`. They join 17 changes.
- **Result (15 November 2026):** [`levers_rules_and_changes.md`](levers_rules_and_changes.md). Of the 47 reform rules, 25 created their restriction and stay rules, 10 changed a rule already in the register and 12 tightened one that is not (12 standing rules to add). Of the 144 changes, 66 changed a rule in the register, 45 a rule not in it (42 rules to add if their marks are negative), 5 removed a rule, 25 change nothing that weighs on productivity and 3 are not yet in force. The links wait on the field (decision 2); the standing rules wait with them, so that no rule is counted twice.

### Phase 3. Quote and check each rule's coding

For each of the 102 coded rules:

- find its operating provision in the official register and quote it word for word, with a pinpoint;
- check its kind, when it bites and whom it binds against that quote;
- record any threshold with its value, unit, date and trigger;
- record the maximum penalty where the provision states it, ready for when the schema scores penalties.

Severe and Major rules come first (56), then Minor (46).

**Where the quote goes (decision 3).** The recommended vehicle is a requirement file nested in the item (`records: [item id]`). It already carries quoted sources, kind, triggers and reach, so it needs no schema change. The website session then lets an item reach "law quoted", and read its severity, through that nested requirement.

**Law links.** At the same time, add official-register links to the 151 laws without one, rules first.

| Source | How |
|---|---|
| Commonwealth | The Federal Register of Legislation API |
| Qld, Tas, ACT, WA, NT and Vic | The toolkit's state adapters |
| NSW and SA | Search results, marked unverified, because their sites refused connections from this environment |

**Coding corrections.** Corrections to entries in `rule-coding.json` follow decision 4.

**Batch 1 (15 November 2026):** [`levers_quoted_rules.md`](levers_quoted_rules.md). Of the 56 Severe and Major coded rules, 16 already had a fitting quoted requirement, 19 now have one (18 new and 1 attached; the Default Market Offer gained a second quoting its price cap), 8 have one quoting a different Act (a fix is proposed), 1 was found repealed (the NT minimum price on alcohol, from 1 March 2025), 6 are blocked (Victoria), 2 are policies with no law, 2 are left for later and 2 become changes under phase 2. 27 instruments gained an official register link. Four coding corrections would change a rule's class; they go to the website session as a list.

**Batch 2 (16 November 2026):** of the 46 Minor coded rules, 23 now have a new quoted requirement (transfer and insurance duty in 6 states, container deposit schemes in 6, four Commonwealth rules and the WA short-term rental register) and 1 an existing one attached (customs duty). 4 are blocked (Victoria), 2 have no law, the 8 NDIS transfers become changes under phase 2 and the 8 building code adoptions wait for their standing rules. 17 more instruments gained a register link. One proposed correction would change a class: the container deposit schemes make a supply arrangement a condition of supplying, so they may score as a registration before trading (Minor to Major, narrow).

### Phase 4. Count each rule once, and give it a regime

**Pairs.** Confirm each of the 29 requirements that cite an item's Act without naming the item.

- **Probably the same rule listed twice:** the coastal trading licence and the 2012 coastal trading reform; foreign investment notification and screening; customs duty and import tariffs; the state builder licences and each state's occupational licensing setting.
- **Probably not:** some only share an umbrella Act, such as the industry codes under the Competition and Consumer Act.

Nest the true pairs through `records`, so each rule is ranked once.

**Regimes.** Give the 19 rules that lack one a regime: state transfer and insurance duties, foreign investment, postal services and sustainability reporting. Each regime needs a quoted basis, and an entry in `regime-purposes.json`.

### Phase 5. Sharpen exposure

| Rule | Fix |
|---|---|
| The 16 rules that name only a division, and the 12 that name no industry | Narrow each to the classes its law names, using the phase 3 quote |
| The 28 upper bounds | Check that each states its condition or activity |
| Rules near the 25% line between wide and narrow | Recheck them |

Knock-on exposure from the input–output tables, and licensed workers from occupation by industry, stay with the website session (inputs 1 and 5 in the [policy-tool plan](plan_policy_tool.md)).

### Phase 6. Fill gaps where version 2 scores highest

The ranking can only rank the rules in the register, and the register follows what reviews have written about (policy-tool plan, findings 1 and 6). Screen the catalogues already ingested (every Commonwealth Act and instrument, and the state catalogues) for the kinds that score most:

- caps on numbers;
- exclusive rights;
- bans;
- ownership limits;
- price controls.

Draft those found as quoted requirements. Check [`plan_states.md`](plan_states.md) and the state branches first, so nothing is drafted twice.

Guidance that is enforced as if it were law ([scoping note](scoping_regulatory_guidance.md), P-4) could later be coded as a standard here. It is not in this phase.

### Phase 7. Re-mark, review and publish

- **Re-mark only what phases 2 to 6 changed:** new settings, and reform rules re-based under decision 1. Assessments keep `"framework": "1.0"`.
- **Zero totals:** confirm that the 49 requirements whose marks add to zero are neutral.
- **Rebuild and check:** rebuild the generated files, and check the new rows on Register data.
- **Write up:** a short methods note and one decision row for each phase.
- **Owner's spot check:** a sample of about 20 rules, Severe and Major first. The register is checked by an AI process, not a person.

### Phase 8. Cost each licence

Added at the owner's request on 16 November 2026, and decided the same day (DECISIONS E-173). The [scoping note](scoping_licensing_cost.md) has the background.

- **In scope:** what a licence costs the business that holds it, at entry and at each renewal:
  - its fees;
  - the direct staff time to apply and renew, valued at the Office of Impact Analysis's labour rate.
- **How:** each licence is costed through the calculator already in `regulatory-burden-tool/`, which implements the *Regulatory Burden Measurement Framework*. Fees are shown beside the burden figure, because the framework treats them as transfers to government.
- **Beside, not inside:** costs stand beside a rule's severity and impact class, and do not change them.
- **Out of scope:** the cost of licensing to the whole economy. Nothing is estimated for entry, prices or productivity, and no economic estimates are attached.
- **Pilot:** builder, plumbing and liquor licences in the 8 jurisdictions.
- **Scaling:** the other licence families from the law and regulators' published fees, before ABLIS (the owner applies for the ABLIS key after that).
- **Steps:**
  - 8.2 fields for the cost facts (the website session; meanwhile a sourced input file on this branch);
  - 8.3 and 8.4 the pilot's fees and times;
  - 8.5 costing;
  - 8.6 showing costs on the site (the website session);
  - 8.7 scaling to the other licence families.

**Progress (16 November 2026):**

- **Pilot done:** 21 of the 24 licences are costed in [`licence_costs.md`](licence_costs.md). That is builder, plumbing and liquor licences in NSW, Qld, SA, WA, Tas, the ACT and the NT.
- **Victoria (3 licences):** blocked. Its regulators and register refuse this environment's requests.
- **Liquor in NSW and SA:** only the entry fee is counted. Neither state publishes the annual fee as an amount.
- **The NT:** the revenue unit value ($1.49) is from search results, so it is not verified.
- **Next:** scale to the other licence families.

**Progress (17 November 2026, DECISIONS E-175):**

- **Scaled:** security business licences (Qld, WA, NSW, ACT) and motor dealer licences (Qld, SA, WA, Tas, ACT, NT): 31 licences in all.
- **Not costed:** NSW motor dealers, SA, Tas and NT security, and Victoria. The note gives each reason.
- **Shown (step 8.6):** on Legislative levers, inside each costed requirement, and in Register data. The Industry lens is left to the website session.
- **Next:** more families when the owner asks (asbestos removal, high-risk work and driving instructors are in all 8 jurisdictions). Batching resumes now.

**Batching was paused** (owner, 16 November 2026) until phase 8 was done, and resumed on 17 November 2026. It is logged as P-5 in [`parked_items.md`](parked_items.md). The work left, in order:

1. **Phase 3 leftovers:**
   - Victoria, once the authorised PDFs are saved;
   - ~~Queensland outside automatic mutual recognition~~: quoted on 17 November 2026 (`qld-mutual-recognition-notice`);
   - ~~the building code adoptions and Queensland's 2am limit, with their standing rules~~: done on 14 December 2026 (E-408): the 2am limit quoted as `qld-liquor-trading-hours`, and the adoptions linked to the building code requirements.
2. ~~**Phase 2:** the links and the 12 standing rules~~: done on 14 December 2026 ([note](levers_rule_links.md)), with the field added here at the owner's request (E-408). 118 reforms name their rule, 5 remove one; 22 wait for a rule to be drafted. On 23 December 2026 (E-409) 14 more were drafted and linked; 8 wait (the ACT CTP scheme and Victoria).
3. ~~**Phase 4:** pairs and the 19 rules without a regime~~: done on 17 November 2026 ([note](levers_pairs_and_regimes.md)). No pair nested; all 19 items and 74 of 84 requirement rows given a regime.
4. ~~**Phase 5:** exposure~~: done on 17 November 2026 ([note](levers_exposure.md)). Employer and threshold rules counted as they bind; 12 rules move from Major, wide to Minor.
5. **Phase 6:** the gap screen of the highest-scoring kinds. Batch 1 done on 17 November 2026 ([note](levers_gap_screen.md)): 10 items. Batch 2 done on 2 December 2026: 12 items in the other states (E-400). Batch 3 done on 4 December 2026: 16 items for regulated electricity prices, taxi fare caps, WA FuelWatch, the WA poker machine ban and 3 statutory monopolies (E-401). Batch 4 done on 4 December 2026: 11 items for the WA Synergy franchise, towing fee caps, reserve price powers and NSW rice vesting (E-402); Batch 5 done on 4 December 2026: 8 items for water price regulation and workers' compensation provider fee caps (E-403). Batch 6 done on 7 December 2026: the ACT workers' compensation premium cap and NSW medico-legal fee caps (E-404).
6. **Phase 7:** re-marking and your spot check. Done on 7 December 2026 ([note](levers_phase7.md)): 13 phase 6 items change class once coded, coding proposed for 51, and 22 items listed for your spot check (E-405).

## 4. Decisions (owner, 15 November 2026)

| # | Question | Recommended | Decided |
|---|---|---|---|
| 1 | A reform that tightened an existing restriction: add the standing rule as a setting and make the reform its change, or re-mark the reform against no rule? | Add the standing rule. It keeps one counterfactual for each kind of item | Add the standing rule as its own item, make the reform its change, and mark the change |
| 2 | How a change names its rule: an explicit field from the website session, or reuse families for now? | An explicit field. Families mean one policy across governments, and using them for links would blur that | A dedicated field |
| 3 | Where a register item's quoted obligation lives: in a nested requirement, or in new fields in `rule-coding.json`? | A nested requirement. It needs no schema change | Attach the requirement |
| 4 | May this branch correct existing entries in `rule-coding.json`, or should it send the corrections to the website session? | Send a list, unless the owner says otherwise. The file is the website session's | Send a list |
| 5 | Phase 6 scope: only the highest-scoring kinds, or every kind? | The highest-scoring kinds. They decide the top of the ranking | Only the highest-scoring kinds for now; lower ones may follow later |

## 5. Limits

- **Coded, not verified.** Severity and the classes rest on coding drafted by AI-assisted desk research. Phase 3 checks it against the law, but no person has reviewed it.
- **Not scored yet.** Fees, waiting times and renewal periods wait on ABLIS. Penalties can be recorded from the text now, but score nothing until the schema takes them.
- **No comparing states.** State coverage is uneven: 306 Commonwealth requirements against 21 to 56 per state. States are not compared or ranked until it is even (E-161).
- **Not an estimate.** An impact class describes a rule's kind and reach. It does not estimate its effect.
