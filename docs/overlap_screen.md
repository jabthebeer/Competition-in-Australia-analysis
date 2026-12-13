# Where regulation overlaps: a screen of the register

*Methods note, 4 December 2026 (DECISIONS E-604). Script: `alicia/scripts/overlap_screen.py`. Reviews of Commonwealth–state pairs: `regulation-register/overlap-reviews.json`. Outputs: `data/processed/overlap/`.*

## Why

The owner asked (4 December 2026) for more of the register's data to be used to find where regulation overlaps, before the regulatory map tags it. Two kinds of overlap matter:

- **repeated across the states:** each state makes its own version of the same rule, so a business working in several states meets several versions;
- **made by both the Commonwealth and a state:** a business meets a Commonwealth rule and a state rule for the same activity.

The register already held some of this, in the regimes' issue tags (10 duplicative, 3 Commonwealth–state overlap). The screen adds 6 more signals, drawn from data the register and the legislation catalogues already hold.

## The signals

| Signal | What it is | Source | Rows |
|---|---|---|---|
| Same requirement | A register requirement family is drafted for 2 or more jurisdictions, counting a jurisdiction that holds the same setting with no business duty drafted | Register requirements and items | 169 |
| Same setting | Existing settings (register items) of one family in 2 or more jurisdictions, where no requirement family matches (E-406) | Register items | 9 |
| Same law name | An Act or regulation of the same name is in force in 2 or more jurisdictions, and at least one is business-relevant | The 9 legislation catalogues, compared with the text in the Open Australian Legal Corpus | 283 (269 names) |
| Both tiers, same function | A regime's layers say a Commonwealth body and a state body both license, approve, inspect or set rules | Register regimes | 24 (21 regimes) |
| Shared administration | One requirement whose same function is done by both a Commonwealth and a state body | `requirement_agencies.csv` (E-148) | 7 |
| Register issue | The regime's sourced issues tag it duplicative, Commonwealth–state overlap or multi-agency | Register regimes | 18 |
| Commonwealth–state pair | A Commonwealth requirement and state requirements of the same kind in the same regime, reviewed | Register requirements and `overlap-reviews.json` | 97 |
| A source says duplication | A register record, recommendation or evaluation whose sourced text describes duplication | Register | 9 |

The counts are as at 7 December 2026 and change as the register grows; the CSV files hold the current figures.

## The files

- `overlap_signals.csv`: one row per signal. For each one it gives the register requirement ids and the laws behind it, each law with its id in its official register (for example `CTH C1953A00095: National Health Act 1953`).
- `overlap_laws.csv`: one row per signal and law, giving the specific legislation each signal rests on. Each row has the jurisdiction, the register id, the title, a link to the official text and the requirements that cite it. Laws come from 3 places:
  - for requirement signals, the laws each requirement cites, taking the id from the requirement or, where it gives none, from the jurisdiction's catalogue;
  - for law-name signals, the catalogue listing in each jurisdiction;
  - for source signals, the record's instruments.

  Signals about a whole regime, such as its layers or its issue tags, name no law.
- `same_name_laws.csv`: every law name in force in 2 or more jurisdictions, with each jurisdiction's title and register id, and the text comparison.
- `regime_overlap.csv`: one row per regime, with the count of each signal and of the laws they name.
- `overlap.json`: the same data, keyed for the regulatory map page.

## What the screen finds

**Repeated across the states.**

- 168 of the register's 521 requirement families are drafted for 2 or more jurisdictions. 20 are in all 8 states and territories.
- In 114 of the 168, the gap log records at least one jurisdiction where the requirement was searched for and not found. So most repeated requirements also vary in who has them.

**Existing settings repeated across the states** (E-406, 7 December 2026). The levers items added in phase 6 were given families, so the screen now reads them:

- 9 setting families are held in 2 or more jurisdictions with no matching requirement family. 6 are older items (payroll tax, planning and zoning, insurance and transfer duty, pharmacy ownership, occupational licensing). The new ones are water price regulation (6 jurisdictions), casino licence caps (4) and reserve powers to fix gas and fuel prices (4).
- 2 requirement families gain jurisdictions that hold the setting through a State body, with no business duty to draft: exclusive lottery licences (South Australia and Western Australia, now 4 jurisdictions) and exclusive wagering (Western Australia, now 7).
- The other levers families (gaming machine caps, taxi fares, towing fees, regulated electricity prices, provider fee caps) were already counted through their requirements.
- No Commonwealth item shares a family with a state setting. The Commonwealth–state pairs for these markets are among the requirements: the Default Market Offer and state electricity prices are split by coverage, and wagering levies partly overlap state point of consumption tax.

**Same law names.**

- 269 law names are in force in 2 or more jurisdictions, and 118 in 3 or more.
- Where the corpus holds 2 or more texts, the share of shared 7-word passages sorts them:
  - 145 are **own text**: the same subject, written separately in each place. Examples are the Architects Acts, Taxation Administration Acts and Biosecurity Acts. This is repetition with variation.
  - 15 are **near copies**. Most are one national or model law that each state applies, such as the Heavy Vehicle National Law regulations, the Rail Safety National Law and the Legal Profession Uniform Law. Others are the model work health and safety regulations, copied by the Commonwealth, NSW, Queensland, SA and Tasmania.
  - 12 are **partly shared**. Examples are the Work Health and Safety Acts (median 34% shared) and the Food Acts.

**Made by both the Commonwealth and a state.**

- 35 law names are in force in both the Commonwealth and at least one state.
- In 21 regimes, Commonwealth and state bodies do the same function.
- 7 requirements have the same function shared between tiers, such as consumer law enforcement by the ACCC and the state fair trading offices.
- Of the 70 Commonwealth–state pairs that the wording alone could not settle, the review found:
  - 3 **overlaps**: Premises Standards and NCC access rules; National Employment Standards and state long service leave; PBS approval and state pharmacy premises approval.
  - 6 **partial overlaps**: medicine making and wholesale; wagering levies and state point of consumption tax; fuel reporting; embryo research and fertility clinic licences.
  - 6 **splits by coverage**, and 55 different activities.

**Regimes with the most overlap signals that span the Commonwealth and a state.** In order: consumer law, gambling, mining and petroleum titles, hazardous chemicals and dangerous goods, work health and safety, and therapeutic goods and poisons (`regime_overlap.csv`).

## Limits

- **Signals, not findings.** A law name or requirement in several jurisdictions shows repetition. It does not show that one national rule would be better. Some repetition is a deliberate national scheme with one regulator, which is the near-copy case.
- **Text is compared for 6 jurisdictions only.** The corpus has no Victorian, ACT or NT text, so those laws are matched by name alone (96 names are "not compared"). Texts are compared as the corpus holds them (2024–25), on a quarter sample of 7-word passages, so amendments made at different times lower the shared share.
- **Same name, different law.** A same-name match can join unrelated laws. Examples are the Taxation Administration Acts, which each run a different state's taxes. These show as own text.
- **The pair review is a draft.** The Commonwealth–state pair review is AI-assisted desk work from the requirements' own descriptions in the register, and a person has not checked it yet. A new pair shows as "check" until it is reviewed. Pairs are formed only within a regime and a kind of requirement, so an overlap across regimes is missed.
- **The register drives the screen.** A rule the register does not hold yet cannot show as overlapping.
- **Setting families have no gap log.** The gap log takes requirement families only, so a same-setting row cannot say where the setting was searched for and not found. For water price regulation Queensland is not recorded; for casino licence caps, Queensland, Western Australia and the NT; for reserve price powers, New South Wales, Tasmania and the NT. Victoria is parked.

## Rebuild

From `alicia/`, run `uv run python scripts/overlap_screen.py`. This takes about 20 seconds with the corpus in `data/raw/oalc/` (`scripts/fetch_oalc.py`). Without the corpus, it keeps the last text comparison.
