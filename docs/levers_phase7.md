# Levers re-evaluation, phase 7: re-marking and spot check

DECISIONS E-405, 7 December 2026. Phase 7 of the [levers plan](plan_levers_reevaluation.md) re-marks what phase 6 added, checks the register for consistency and samples rules for the owner to check. The script is `alicia/scripts/levers_phase7.py`.

## What was checked

- **Scope:** the 58 items that phase 6 added in batches 1 to 6 ([gap screen note](levers_gap_screen.md)). Reform rules re-based under decision 1 are not re-marked here. They wait on phase 2, which needs a field from the website session.
- **Marks kept:** every assessment keeps `"framework": "1.0"`. No marks were changed. Where a mark looks out of line, it goes to the owner's spot check instead.

## Impact class from marks and once coded

Until the website session adds coding to `rule-coding.json`, an item's impact class comes from its marks alone. The script works out the class each item would get once coded, using the coding proposed for it.

| Class | From marks | Once coded |
|---|---|---|
| Major, narrow | 23 | 26 |
| Minor | 28 | 25 |
| Not classed (marks add to zero) | 7 | 7 |

No phase 6 item is Severe or Major, wide. The businesses they reach are a small share of their industries, or the coding binds only some of them.

13 items change class once coded:

- **8 rise to Major, narrow:** the gaming machine caps in NSW, Queensland, SA, Tasmania, the NT and the ACT, the Tasmanian high-roller casino licence cap, and the Qantas foreign ownership limit. Their marks total −1, but a cap at entry scores high on severity.
- **5 fall to Minor:** regulated electricity prices in Queensland, the NT, Tasmania and WA (Synergy's tariffs), and WA FuelWatch's 24-hour price hold. Their marks total −2, but a price control or standard on operations scores medium.

The full table is [`review/levers_phase7_classes.csv`](review/levers_phase7_classes.csv).

## Proposed coding for the website session

[`review/rule_coding_proposals_levers.json`](review/rule_coding_proposals_levers.json) holds coding for the 51 items not yet in `rule-coding.json`. It replaces the tables in the batch notes, with 2 corrections:

- **No `ban` kind.** The WA poker machine ban and the Synergy franchise are coded as `cap` at entry (a cap of zero outside the casino, and of one retailer).
- **No `conduct` kind.** WA FuelWatch is coded as `standard`.

Coding stays with the website session, which owns `rule-coding.json`.

## Consistency checks

- **Requirement fixed:** `wa-gaming-machine-ban` had an ongoing trigger, unlike the rest of its family. It now has an entry trigger, as the other gaming machine caps do.
- **Requirement kinds:** the requirement kind list has no `cap` or `price-control`, though the coding kinds do. The cap and price-control requirements are filed as `licence` or `other`. This is flagged to the website session; nothing was changed.
- **Gaming machine marks:** gaming machine caps are marked −1 and casino licence caps −3. Both cap entry. The spot check asks whether −1 is too light.

## Zero totals

The plan asked to confirm that the 49 requirements whose marks add to zero are neutral. The count is now 67, and none has all its marks at zero. Each has marks that offset:

- disclosure duties (retail leases, retirement villages, land lease, funeral prices, fuel prices): +1 competition, −1 burden;
- portable long service registration: +1 labour, −1 burden;
- a few Commonwealth items, such as media control limits.

These are not neutral; their effects cancel on the marks. They are left unclassed by design: an impact class is given only when marks add to less than zero. 7 phase 6 items (water price regulation, and the airport and media ownership limits) are in the same position.

## Owner's spot check

[`review/levers_spot_check.csv`](review/levers_spot_check.csv) lists 22 items, each with a question and blank columns for a verdict and note:

- the 13 items that change class once coded;
- the lowest-scoring item, the Synergy franchise (−5);
- one sample each of the casino caps, wagering and lottery exclusivities, plus rice vesting, the WA poker machine ban and the financial sector ownership limit;
- 2 items whose marks add to zero (IPART water prices, media ownership limits).

## Limits

- **Proposed, not applied.** Classes once coded depend on the website session accepting the coding.
- **No new reading of the law.** Phase 7 uses the quotes and marks phase 6 recorded.
- **AI process.** The register is checked by an AI process, not a person, which is why the spot check matters.

## Owner's spot check, 14 December 2026

DECISIONS E-407. The owner gave a class to each of the 22 items in [`review/levers_spot_check.csv`](review/levers_spot_check.csv), which now holds the verdicts. 13 items agreed with the class from marks or once coded. The others were settled as follows:

- **Gaming machine caps (6) and the Tasmanian high-roller casino cap: Minor.** Their marks (−1) stand. Any `cap` coding scores high on severity and would lift them to Major, narrow, so their coding is withdrawn from the proposals. They keep their class from marks until severity can tell a cap on machines in a venue from a cap on the number of firms.
- **Qantas foreign ownership limit: Major, narrow.** The owner noted that the literature treats airline ownership limits as a major issue. A competition mark (−1) was added, so the total is −2 and the class is Major, narrow from marks as well as once coded.
- **Regulated electricity prices (4): Major, narrow.** Their marks stand. The proposed coding now binds `all` retailers selling to the regulated customers, not `some`, so the price control scores high and the class holds once coded.
- **WA FuelWatch: Minor.** No change; the proposed coding as a `standard` already gives Minor.
- **IPART water prices: Major, narrow.** The prices-taxes mark of the water price items was changed from +1 to −1 across the family (NSW, SA, Tasmania, the ACT and the NT), since the regulated monopoly is kept and its prices are set by regulation, not competition. Totals go from 0 to −2. Coding is now proposed for all 6 water items as a price control binding `all`, since each regulated utility is the only supplier. Western Australia's water charges (−1) become Major, narrow once coded.
- **Media ownership limits: not classed.** No change.

After the spot check, 2 phase 6 items change class once coded (WA FuelWatch to Minor, WA water charges to Major, narrow), and the proposals hold coding for 49 items.
