# What New South Wales council plans let businesses do, and where

*Methods note for the New South Wales (NSW) planning pilot, 23 December 2026 (DECISIONS E-900 and E-901). Draft: compiled by AI-assisted desk research and not yet checked by a person.*

## What we found

- **Productivity Support zones discourage competition with centres.** All 92 plans read that have Zone E3 Productivity Support give it 2 objectives: that uses 'do not compete with' uses in surrounding centres, and that 'certain retail and commercial activity' is limited to keep those centres viable. The council must have regard to these objectives when it decides an application (cl 2.3(2)).
- **Neighbourhood supermarkets are capped at 1,000 square metres** in all 146 plans read.
- **46 councils have their own limits or tests.** 35 councils limit the size, number or kind of businesses on named land. 20 councils must weigh effects on the hierarchy of centres, or the economic impact.
- **Almost no business use is allowed without consent in the plans.** In zones E1 to E5 and MU1, the share is 0.2% of plan, zone and use combinations. State rules on exempt and complying development are separate and add to this.

Share of plans that prohibit a use, by zone (%):

| Use | E1 Local Centre | E2 Commercial Centre | E3 Productivity Support | E4 General Industrial | MU1 Mixed Use | R2 Low Density Residential |
|---|---:|---:|---:|---:|---:|---:|
| Plans with the zone (number) | 120 | 66 | 92 | 123 | 86 | 86 |
| Shops | 0 | 0 | 86 | 98 | 0 | 98 |
| Specialised retail premises | 0 | 2 | 0 | 81 | 0 | 100 |
| Office premises | 0 | 0 | 0 | 89 | 0 | 97 |
| Restaurants or cafes | 0 | 0 | 30 | 79 | 0 | 95 |
| Medical centres | 0 | 0 | 14 | 86 | 0 | 80 |
| Child care centres | 0 | 0 | 0 | 77 | 0 | 0 |
| Indoor recreation, such as gyms | 0 | 0 | 0 | 15 | 0 | 74 |
| Warehouses | 76 | 83 | 0 | 0 | 67 | 98 |

The benchmark is the [National Competition Policy commercial planning and zoning guidelines](https://federalfinancialrelations.gov.au/sites/federalfinancialrelations.gov.au/files/2025-03/Approved%20-%20NCP%20Commercial%20Planning%20and%20Zoning%20Guidelines.docx), approved on 27 February 2025. They ask governments to remove effects on the viability of existing businesses, and limits on types of retail stores, from planning decisions. They let a hierarchy of centres stay in strategic plans, subject to a public interest test, but not in the assessment of individual proposals.

## Files

All are in `data/processed/legislation/`, built by `alicia/scripts/nsw_planning.py`.

| File | One row for each |
|---|---|
| `nsw_zone_uses.csv.gz` | plan, zone and use (305,500 rows; 130 uses), with the status and what decided it |
| `nsw_zone_use_summary.csv` | zone and use: how many plans allow or prohibit it |
| `nsw_planning_zones.csv` | plan and zone (2,350 rows), with the date of the text read |
| `nsw_planning_size_limits.csv` | plan and use limited by clause 5.4 |
| `nsw_planning_restrictions.csv` | rule that can limit competition (431 rows), with its words, aim and source |
| `nsw_zoning_map_index.csv` | plan, council and zone on the state's zoning map |

## Method

1. **Text.** We read 146 local environmental plans in the Open Australian Legal Corpus. The NSW legislation website refuses automated requests.
2. **Status of each use.** The narrowest term a zone's Land Use Table names decides the status. If it does not name the use, the broader type in the plan's dictionary decides. If neither is named, the table's catch-all does.
3. **Rules that limit competition.** Pattern searches found candidate clauses. Locally written limits and economic tests were then read one by one. Zone objectives, separation rules and the shared clause on the hierarchy of centres were picked by pattern (`coded` says which).
4. **Checks.** The script stops if a quote is not in the plan word for word. A random sample of 42 statuses, 14 for each way of deciding, was compared with the plans' tables and all agreed ([record](review/nsw_planning_check.csv)).
5. **Register.** 57 requirements were added: 55 for councils and 2 for the state. Rules that keep sex services premises away from homes or schools are in the data only, because their stated aim is amenity.

## Limits

- **The text is not current.** Plans were read as at dates from 2023 to March 2025. The state's zoning map, current to December 2026, shows zones that some of the texts lack. The largest gap is Canterbury-Bankstown, whose text still has the old business and industrial zones. `map_zones_not_in_text` lists them.
- **5 plans on the map were not read:** Edward River 2013 (not in the corpus), and Lord Howe Island 2010, Shellharbour Rural 2004, South Sydney 1998 and Sutherland Shire 2006 (no standard table).
- **State precinct plans were not read.** The Western Parkland City, Central River City, Eastern Harbour City, Regional, and Industry and Employment policies have zones and retail caps of their own.
- **Permissions for single sites were not coded.** Schedule 1 of the plans has about 74 candidates with a cap.
- **'With consent' is not a yes.** It means a business can apply. Clause 4.6 can let a council vary some limits, but the plan we checked excludes clause 5.4, which holds the supermarket cap.
- **A share of plans is not a share of land or of businesses.** Zone areas by council come in a later step.
- **No effect is estimated.** The marks in the register are economic reasoning, not evidence that a rule raised prices or kept a business out.
- **The Standard Instrument was not read.** The state wording is quoted from council plans that follow it.
