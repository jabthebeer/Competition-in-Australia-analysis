# Levers re-evaluation, phases 2 and 3: each change linked to its rule

DECISIONS E-408, 14 December 2026. The owner approved this branch adding the field that the website session was asked for on 15 November 2026 (E-170), so that phases 2 and 3 of the [levers plan](plan_levers_reevaluation.md) could finish.

## The field

Register items have 2 new optional fields, for reforms only:

- `changes_rules`: the register items or requirements whose rule the reform made, tightened or loosened;
- `removes_rule`: the reform removed a rule outright, so there is no rule for it to sit under.

`alicia validate` checks that each id exists and that only reforms use the fields. A reform that names a rule is a change, not a rule of its own, even when it is in force and its marks are negative (`exposure.is_standing`). The site's change links read the field (`explorer.link_changes`), and an item reaches "law quoted" through a requirement inside it that quotes the law (decision 3).

## What was linked

The links follow the phase 2 sort in [`levers_rules_and_changes.csv`](levers_rules_and_changes.csv), with ids updated to the requirements drafted since.

| Result | Reforms |
|---|---|
| Names its rule | 118 |
| Removes a rule (abolished duties, the wheat single desk, two electricity franchises) | 5 |
| Rule not in the register yet | 22 |

- **Requirements moved out of the reforms that held them:** 34. They are rules in their own right, with the reform as their change: the 7 state work health and safety primary duties, aged care provider registration, the dairy, grocery, franchising and horticulture codes, the building code and plumbing code adoptions, small amount credit cost caps, pharmacy-only vape supply and Queensland pharmacy ownership.
- **Requirements found since the sort:** the transfer duty, heavy vehicle, food safety supervisor, energy retailer authorisation and gaming machine requirements drafted by other batches now serve as the rules for 15 reforms the sort marked "rule to add".
- **The 2025 building code adoptions** (7, added after the sort) link to the building code requirements they amend.

## Phase 3: the last rules quoted

- **Queensland's 2am limit:** a new requirement, `qld-liquor-trading-hours`, quotes the Liquor Act 1992 (Qld) ss 9(1A) and 86(1): ordinary trading hours end at midnight, and regular extended hours at 2am (3am in a safe night precinct). The 2016 reform is now its change. The family `liquor-trading-hours` is new, so its 7 other jurisdictions are logged in the coverage checklist (Victoria blocked, the rest not searched).
- **The 2022 building code adoptions:** the standing rules are the building code requirements that the NCC work drafted (`<state>-building-code-housing` and `-class-2-9`), so no new rule was needed.

## Effect

24 reforms that counted as rules are now changes, so no rule is counted twice. 6 of them were Major, narrow: coastal trading, pharmacy location rules, small amount credit caps, the vaping reforms, Queensland pharmacy ownership and Queensland's 2am limit. Each rule they changed is still counted, through its own item or requirement. No requirement changed class.

## Not done

- **22 reforms whose rule is not in the register.** Pharmacist prescribing limits (8), compulsory third party insurer licensing (3), card surcharging, insolvent trading, merger notification, offshore safety cases, the Commonwealth primary duty and 6 Victorian rules. Each needs a quoted requirement first; the Victorian ones wait for the authorised texts.
- **Victoria's building code adoptions** wait for the Victorian texts.
- **Coding corrections** in `rule-coding.json` (decision 4) remain with the website session.
