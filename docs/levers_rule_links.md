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

## Rules drafted, 23 December 2026

DECISIONS E-409. 14 of the 22 reforms waiting for their rule now name one. Each new requirement quotes the law in force today, so the reform is its change.

| Reform | Rule drafted | Law quoted |
|---|---|---|
| Card surcharges limited to the cost of acceptance (2016) | `cth-card-surcharging-standard` | Competition and Consumer Act 2010 s 55B |
| Mandatory merger notification (2026) | `cth-merger-notification` | Competition and Consumer Act 2010 ss 45AY, 51ABE |
| Safe harbour for directors (2017) | `cth-insolvent-trading-duty` | Corporations Act 2001 s 588G |
| NOPSEMA (2012) | `cth-offshore-safety-case` | Offshore Petroleum and Greenhouse Gas Storage (Safety) Regulations 2024 s 2.44 |
| Model WHS laws, the Commonwealth (2012) | `cth-whs-primary-duty` | Work Health and Safety Act 2011 (Cth) s 19 |
| New CTP scheme, NSW (2017) | `nsw-ctp-insurer-licence` | Motor Accident Injuries Act 2017 (NSW) ss 9.1, 9.2 |
| CTP opened to private insurers, SA (2019) | `sa-ctp-insurer-approval` | Motor Vehicles Act 1959 (SA) ss 99, 101 |
| Pharmacists treat urinary tract infections (NSW, Qld, SA, WA, Tas, ACT, NT) | `<state>-prescribing-authority` | NSW Poisons and Therapeutic Goods Regulation 2008 s 32; Qld Medicines and Poisons Act 2019 s 38; SA Controlled Substances Act 1984 s 18; WA Medicines and Poisons Act 2014 s 14(3); Tas Poisons Act 1971 s 26(1B); ACT Medicines, Poisons and Therapeutic Goods Act 2008 s 40; NT Medicines, Poisons and Therapeutic Goods Act 2012 ss 5, 87 |

- **Queensland CTP** (`qld-ctp-insurer-licence`, Motor Accident Insurance Act 1994 ss 62, 95) is drafted too, for coverage. No Queensland CTP reform is in the register.
- **The Commonwealth WHS duty** joins the `whs-primary-duty` family, so the overlap screen now pairs it with the 8 state and territory duties.
- **Marks.** Each rule is marked against having no rule. Licensing and approval rules carry entry and burden marks. Merger notification and card surcharging also carry a positive mark, matching their reforms. The prescribing rules carry competition −1, because they decide which professions may prescribe.
- **Effect on counts.** All 14 reforms had positive or zero totals, so none counted as a rule before. No class or count changes.
- **Gaps logged.** The 2 new state families log 6 gaps. CTP: the ACT register refused the Motor Accident Injuries Act 2019 (HTTP 999); WA, Tasmania and the NT are not searched yet (a single public insurer is expected); Victoria is blocked. Prescribing: Victoria is blocked.
- **Limits.** Tasmania's Act limits who may sell or supply prescription medicines and has no separate prescribing offence, so its rule quotes the supply limit. Queensland's quote says a person must prescribe "in the authorised way"; the regulation that lists who is authorised is not quoted. The NT section numbers were read from the PDF layout.

## Not done

- **8 reforms whose rule is not in the register.** The ACT's CTP scheme, whose Act the register would not serve, and the Victorian reforms, including pharmacist prescribing, which wait for the authorised texts.
- **Victoria's building code adoptions** wait for the Victorian texts.
- **Coding corrections** in `rule-coding.json` (decision 4) remain with the website session.
