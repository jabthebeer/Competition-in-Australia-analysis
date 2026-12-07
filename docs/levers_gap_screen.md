# Phase 6: the rules that score highest but were missing

*17 November 2026. Draft by Claude Code on the legislation branch, for the owner to check. Phase 6 of the [re-evaluation plan](plan_levers_reevaluation.md), batch 1 (DECISIONS E-179). The screen is `alicia/scripts/levers_gap_screen.py`, and its shortlist is `data/processed/legislation/levers_gap_screen.csv`. Drafted by AI-assisted desk research; not yet checked by a person.*

## Why

The ranking can rank only the rules in the register, and the register has followed what reviews wrote about. Before this batch it coded only 18 caps (with exclusive rights, bans and ownership limits) and 8 price controls: the kinds that score highest. Owner decision 5 (15 November 2026): fill gaps in the highest-scoring kinds first.

## The screen

`levers_gap_screen.py` reads the full text of every law in the Open Australian Legal Corpus (Commonwealth, NSW, Queensland, SA, Tasmania and WA, as scraped from September 2024 to March 2025; Victoria, the ACT and the NT are not in it) and looks for wording that signals the five kinds. It skips laws the register already cites.

| Signal | Laws (first run) |
|---|---|
| A cap on numbers ("moratorium", "maximum number of licences", "no further licences may be granted") | 135 |
| An exclusive right ("exclusive licence", "exclusivity period") | 159 |
| An ownership limit ("unacceptable shareholding situation", "more than 20% of the voting shares") | 71 |
| A price control ("maximum fares … determined", "price determination", "minimum price") | 107 |
| A ban on a business ("must not carry on a business of") | 19 |
| **Laws with any signal** (a law can have several) | **474 before batch 1; 469 after** |

The shortlist is noisy: intellectual property laws grant "exclusive rights", amending Acts repeat their principal Act, and burial rights are exclusive. It is a list for reading, not a finding. Each candidate is checked against the current law before anything is drafted.

## Batch 1

A requirement can only be a licence, registration, standard and so on; a cap, an exclusive right or an ownership limit scores as one only when a register item is coded as a cap. So each rule below is a new register item (an existing setting), with a requirement quoting its law inside it.

| Item | Law | What it does | Requirement inside |
|---|---|---|---|
| `nsw-casino-licence-cap` | Casino Control Act 1992 (NSW) s 6(1) | No more than 2 casino licences | `nsw-casino-licence` (existing) |
| `nsw-lottery-exclusivity` | Public Lotteries Act 1996 (NSW) s 18 | An operator licence may be exclusive; no other may be granted during its exclusivity period | `nsw-exclusive-lottery-licence` (new) |
| `nsw-totalizator-exclusivity` | Totalizator Act 1997 (NSW) s 14 | Only the TAB may hold the off-course totalizator licence during the exclusivity period | `nsw-exclusive-totalizator-licence` (new) |
| `qld-wagering-exclusivity` | Wagering Act 1998 (Qld) ss 4, 22 | Only UBET may be granted race and sports wagering licences, until 30 June 2044 | `qld-exclusive-wagering-licence` (new) |
| `qld-lottery-exclusivity` | Lotteries Act 1997 (Qld) s 237 | The corporation's lottery licence may be exclusive for a set term | `qld-exclusive-lottery-licence` (new) |
| `qld-gaming-machine-numbers-cap` | Gaming Machine Act 1991 (Qld) s 55(4) | No more machines in a venue than the maximum prescribed for its category | `qld-gaming-machine-cap` (new) |
| `cth-qantas-ownership-limits` | Qantas Sale Act 1992 s 7(1)(a) | Foreign ownership of Qantas capped at 49% | `cth-qantas-foreign-ownership-limit` (new) |
| `cth-media-ownership-limits` | Broadcasting Services Act 1992 ss 53, 54 | No more than 1 commercial TV, or 2 commercial radio, licences in a licence area | `cth-media-control-limits` (new) |
| `cth-airport-ownership-restrictions` | Airports Act 1996 | Limits on airline ownership of airport operators, and on cross-ownership | `cth-airport-ownership-limits` (existing) |
| `cth-financial-sector-ownership-limit` | Financial Sector (Shareholdings) Act 1998 s 11 | No stake above 20% in a bank or insurer without the Treasurer's approval | `cth-financial-sector-shareholding-limit` (existing) |

All 26 quotes in the 7 new requirements were found word for word in their sources. Each item is placed in its regime (gambling, aviation, telecommunications and media, financial services), and each new state family has its other jurisdictions logged as not yet searched.

**Marks.** Each item is marked against the framework. The exclusive licences and the casino cap mark −2 on entry and exit and −1 on competition. The airport and media limits mark +1 on competition and −1 on capital, so they total zero and are not classed: they keep owners from concentrating a market, as well as limiting investment.

**Not yet classed by severity.** Until the website session codes them, the new items take their class from their marks. The proposed coding is below.

## Proposed coding for the website session

For `rule-coding.json` (owner decision 4: the file is the website session's).

| Item | Kind | When | Bound | Note |
|---|---|---|---|---|
| `nsw-casino-licence-cap` | cap | entry | all | No more than 2 casino licences (s 6(1)) |
| `nsw-lottery-exclusivity` | cap | entry | all | An exclusive operator licence bars others during its exclusivity period (s 18) |
| `nsw-totalizator-exclusivity` | cap | entry | some | Only the TAB may run an off-course totalizator during the exclusivity period (s 14); bookmakers are not bound |
| `qld-wagering-exclusivity` | cap | entry | some | Only UBET may be granted race and sports wagering licences until 2044 (ss 4, 22) |
| `qld-lottery-exclusivity` | cap | entry | all | The corporation's lottery licence may be exclusive (s 237) |
| `qld-gaming-machine-numbers-cap` | cap | entry | some | Machines in a venue capped at the prescribed maximum (s 55(4)); binds venues with gaming machines |
| `cth-qantas-ownership-limits` | cap | operating | some | Foreign ownership of one company capped at 49% (s 7(1)(a)) |
| `cth-financial-sector-ownership-limit` | cap | operating | some | Stakes above 20% need the Treasurer's approval (s 11) |
| `cth-airport-ownership-restrictions` | cap | operating | some | Ownership limits on airport operators (marks total zero) |
| `cth-media-ownership-limits` | cap | operating | some | Control of licences in a licence area capped (ss 53, 54; marks total zero) |

## Limits

- **NSW quotes** are from the corpus copy of January 2023, which is not itself official; a later change would not show.
- **Exclusivity in force.** The NSW and Queensland lottery Acts allow an exclusive licence; whether the current licence is exclusive, and to when, is in the licence, which is not quoted.
- **Not screened:** Victoria, the ACT and the NT, which are not in the corpus. Their exclusive gambling licences, casino caps and gaming machine caps are the next batch, through their registers.
- **Next batch:** the same families in the other states; price controls (regulated energy tariffs in Queensland, WA and Tasmania; taxi fares); limited-entry fisheries.

## Batch 2

*2 December 2026. Draft by Claude Code, for the owner to check (DECISIONS E-400). Drafted by AI-assisted desk research; not yet checked by a person.*

Batch 1 left 16 cells unsearched: exclusive lottery and wagering licences in SA, WA, Tasmania, the ACT and the NT, and gaming machine caps in NSW, SA, WA, Tasmania, the ACT and the NT. Each was read in the current text on the state's register, apart from NSW, whose register refuses automated requests, so its quotes are from the corpus copy of January 2023. Casino caps in the same states were read at the same time.

| Item | Law | What it does | Requirement inside |
|---|---|---|---|
| `sa-wagering-exclusivity` | Authorised Betting Operations Act 2000 (SA) ss 7(2), 12(9) | Only one comprehensive betting licence; its agreement may make specified betting operations exclusive for a set period | `sa-exclusive-wagering-licence` (new) |
| `tas-totalizator-exclusivity` | Gaming Control Act 1993 (Tas) s 76ZEC(1) | No more than one totalizator endorsement in effect at a time | `tas-exclusive-wagering-licence` (new) |
| `act-totalisator-exclusivity` | Totalisator Act 2014 (ACT) s 12 | Only 1 totalisator licence in force at any time | `act-exclusive-wagering-licence` (new) |
| `nt-totalisator-exclusivity` | Totalisator Licensing and Regulation Act 2000 (NT) s 21 | A licence may exclude any other person from totalisator wagering for its term | `nt-exclusive-wagering-licence` (new) |
| `nsw-gaming-machine-numbers-cap` | Gaming Machines Act 2001 (NSW) ss 10(1), 14, 32(1) | Entitlements capped at 99,000 in the State and at each venue's threshold | `nsw-gaming-machine-cap` (new) |
| `sa-gaming-machine-numbers-cap` | Gaming Machines Act 1992 (SA) s 16(3) | No more than 40 machines under a gaming machine licence | `sa-gaming-machine-cap` (new) |
| `tas-gaming-machine-numbers-cap` | Gaming Control Act 1993 (Tas) ss 101B, 101C | 40 for a club, 30 for a hotel, 2,350 on venue licences in the State | `tas-gaming-machine-cap` (new) |
| `act-gaming-machine-numbers-cap` | Gaming Machine Act 2004 (ACT) ss 25, 104(1) | No more machines than the maximum in the venue's authorisation certificate | `act-gaming-machine-cap` (new) |
| `nt-gaming-machine-numbers-cap` | Gaming Machine Act 1995 (NT) ss 22B, 41(5) | No more machines than the maximum prescribed for the venue's category | `nt-gaming-machine-cap` (new) |
| `sa-casino-licence-cap` | Casino Act 1997 (SA) s 7 | No more than one casino licence | `sa-casino-licence` (existing) |
| `act-casino-licence-cap` | Casino Control Act 2006 (ACT) s 20(1) | Only 1 casino licence | `act-casino-licence` (existing) |
| `tas-high-roller-casino-licence-cap` | Gaming Control Act 1993 (Tas) s 13B(3) | One high-roller casino licence in each of the north and south | `tas-casino-licence` (existing) |

**Marks** follow batch 1: exclusive licences and the single-casino caps mark −2 on entry and exit and −1 on competition; gaming machine caps and the Tasmanian high-roller cap mark −1 on entry and exit.

**Not found (7 cells).**

- **Exclusive lottery licences (SA, WA, Tas, ACT, NT):** none of the five Acts read grants one. In SA and WA the major lotteries are run by statutory bodies (the Lotteries Commission and Lotterywest).
- **Exclusive wagering licence (WA):** none. RWWA, a statutory body, conducts off-course wagering itself.
- **Gaming machine cap (WA):** no cap, because poker machines are unlawful outside the licensed casino (Gaming and Wagering Commission Act 1987 s 85(1)).

A statutory monopoly and an outright ban restrict more than an exclusive licence or a cap, but neither fits these families. They are logged in the gap file as candidates for their own items.

**Proposed coding for the website session** (for `rule-coding.json`, in the same form as batch 1):

| Item | Kind | When | Bound | Note |
|---|---|---|---|---|
| `sa-wagering-exclusivity` | cap | entry | some | One comprehensive betting licence, exclusive by agreement (ss 7(2), 12(9)); online-only limited licences are not capped |
| `tas-totalizator-exclusivity` | cap | entry | some | One totalizator endorsement (s 76ZEC(1)); bookmakers are not bound |
| `act-totalisator-exclusivity` | cap | entry | some | One totalisator licence (s 12) |
| `nt-totalisator-exclusivity` | cap | entry | some | A licence may be exclusive (s 21) |
| `nsw-gaming-machine-numbers-cap` | cap | entry | some | State cap of 99,000 and venue thresholds (ss 10, 14, 32) |
| `sa-gaming-machine-numbers-cap` | cap | entry | some | 40 machines a licence (s 16(3)) |
| `tas-gaming-machine-numbers-cap` | cap | entry | some | 40 a club, 30 a hotel, 2,350 in the State (ss 101B, 101C) |
| `act-gaming-machine-numbers-cap` | cap | entry | some | The certificate's maximum (s 25) |
| `nt-gaming-machine-numbers-cap` | cap | entry | some | The maximum for the venue's category (s 41(5)) |
| `sa-casino-licence-cap` | cap | entry | all | One casino licence (s 7) |
| `act-casino-licence-cap` | cap | entry | all | One casino licence (s 20(1)) |
| `tas-high-roller-casino-licence-cap` | cap | entry | some | One high-roller licence in each region (s 13B(3)) |

**Limits.**

- **NSW** quotes are from the corpus copy of January 2023, which is not itself official.
- **Exclusivity in force.** In SA and the NT the Act allows exclusivity; whether the current agreement or licence grants it, and to when, is in that document, which is not quoted.
- **Prescribed numbers.** The NT and ACT venue maximums are set in regulations or certificates, which are not quoted. The ACT's territory-wide cap (being reduced to 3,500) is in Part 2A and is not quoted either.
- **Responsible bodies.** The SA body comes from the register's existing entry for Consumer and Business Services. South Australian government sites refuse automated requests, so it was not re-checked.
- **Victoria** waits on the owner's uploads.
- **Next batch:** price controls (regulated energy tariffs, taxi fares), then the statutory monopolies and bans found here.

## Batch 3

*4 December 2026. Draft by Claude Code, for the owner to check (DECISIONS E-401). Drafted by AI-assisted desk research; not yet checked by a person.*

Batch 3 covers price controls (regulated retail electricity prices and maximum taxi fares), then the statutory monopolies and the ban that batch 2 found. Each law was read in its current text on the state's register, apart from NSW, whose register refuses automated requests, so its quotes are from the corpus copy of August 2023. The WA documents are the current versions found through the register's law pages.

| Item | Law | What it does | Requirement inside |
|---|---|---|---|
| `qld-electricity-notified-prices` | Electricity Act 1994 (Qld) ss 89A, 90, 91A | Retailers charge standard contract customers the notified prices, set by the Minister or the QCA | `qld-regulated-retail-electricity-price` (new) |
| `tas-electricity-standing-offer-prices` | Electricity Supply Industry Act 1995 (Tas) ss 40, 40AA | The Regulator sets maximum standing offer prices for small customers; the regulated offer retailer may not charge more outside a market contract | `tas-regulated-retail-electricity-price` (new) |
| `nt-electricity-pricing-order` | Electricity Reform Act 2000 (NT) s 44 | The Minister may fix prices for prescribed customers by an electricity pricing order | `nt-regulated-retail-electricity-price` (new) |
| `wa-synergy-regulated-tariffs` | Energy Operators (Electricity Generation and Retail Corporation) (Charges) By-laws 2006 (WA) by-law 4(1) | Synergy's charges for metered supply are those in Schedule 1 | `wa-regulated-retail-electricity-price` (new) |
| `nsw-taxi-fares-order` | Point to Point Transport (Taxis and Hire Vehicles) Act 2016 (NSW) s 76 | Transport for NSW sets maximum fares by order; charging more is barred | `nsw-taxi-maximum-fare` (new) |
| `qld-taxi-maximum-fares` | Transport Operations (Passenger Transport) Act 1994 (Qld) s 91ZR | Maximum taxi fares by gazette notice | `qld-taxi-maximum-fare` (new) |
| `sa-taxi-maximum-fares` | Passenger Transport Act 1994 (SA) s 52D; Passenger Transport Regulations 2024 (SA) reg 67 | Maximum taxi fares by regulation | `sa-taxi-maximum-fare` (new) |
| `wa-taxi-maximum-fares` | Transport (Road Passenger Services) Regulations 2020 (WA) reg 116, Schs 4, 5 | Rank and hail fares capped at the scheduled amounts | `wa-taxi-maximum-fare` (new) |
| `tas-taxi-fare-order` | Taxi and Hire Vehicle Industries Act 2008 (Tas) s 66A; Passenger Transport Services Regulations 2023 (Tas) reg 14(2) | Maximum fares by taxi fare order | `tas-taxi-maximum-fare` (new) |
| `act-taxi-fares` | Road Transport (Public Passenger Services) Act 2001 (ACT) s 60; Regulation 2002 s 144 | Fares determined by the Minister; drivers may not ask for more | `act-taxi-maximum-fare` (new) |
| `nt-taxi-maximum-fares` | Commercial Passenger (Road) Transport Act 1991 (NT) s 26; Taxis Regulations 1992 reg 11 | Maximum fares by gazette notice | `nt-taxi-maximum-fare` (new) |
| `wa-fuel-price-commitment` | Petroleum Products Pricing Regulations 2000 (WA) reg 3 | FuelWatch: each day's prices notified in advance and held for the day | `wa-fuel-next-day-price` (existing; it had no item) |
| `wa-poker-machine-ban` | Gaming and Wagering Commission Act 1987 (WA) s 85(1) | Poker machines unlawful outside the licensed casino | `wa-gaming-machine-ban` (new, in the gaming machine cap family) |
| `sa-lotteries-commission-monopoly` | State Lotteries Act 1966 (SA) s 13(1)(a); Lotteries Act 2019 (SA) ss 4, 10(1) | The Lotteries Commission conducts lotteries; others must be licensed or permitted | none (an item over a State body, with no duty on business) |
| `wa-lotterywest-monopoly` | Lotteries Commission Act 1990 (WA) s 6(1)(a); Gaming and Wagering Commission Act 1987 (WA) s 102 | Lotterywest conducts lotteries; others are unlawful unless permitted or exempt | none |
| `wa-rwwa-wagering-monopoly` | Racing and Wagering Western Australia Act 2003 (WA) s 54 | RWWA conducts totalisator and fixed odds wagering (the TAB) | none |

**Marks.** Regulated electricity prices mark −1 on prices and taxes and −1 on entry and exit, with sector reach. Taxi fare caps mark −1 on prices and taxes only; their direction is mixed, because a cap also protects people who hail a taxi and cannot compare prices. The WA ban and the three monopolies mark −2 on entry and exit and −1 on competition, as the exclusive licences in batches 1 and 2 do. The WA FuelWatch item takes the marks of its requirement and of the NT item.

**Coverage gaps logged** in `requirement-gaps.json` (the coverage checklist):

- **Regulated retail electricity prices:** NSW and SA not found (deregulated; standing offers are capped by the Commonwealth default market offer, `cth-default-market-offer-cap`). Victoria blocked (the Victorian Default Offer is a register item, but its duty is not quoted). ACT not searched.
- **Maximum taxi fares:** Victoria blocked (Commercial Passenger Vehicle Industry Act 2017).
- **Gaming machine cap (WA):** the gap is closed by `wa-gaming-machine-ban`.

**Found in the screen but not yet drafted.** Each needs a new family, so the gap file cannot hold it until a first requirement is drafted:

- The WA law that keeps small electricity customers (under 50 MWh a year) with Synergy, which is not yet identified.
- Notified or regulated gas prices in Queensland and SA.
- Water price determinations in Tasmania and Queensland.
- Towing fee caps and medical fee caps in workers' compensation schemes.
- The Rice Marketing Act 1983 (NSW) vesting of rice.
- General price-fixing powers, mostly unused: the Prices Act 1948 (SA), the Petroleum Products Pricing Act 1983 (WA) maximum price, and the fuel emergency powers in Queensland and Tasmania.

**Proposed coding for the website session** (for `rule-coding.json`, in the same form as batches 1 and 2):

| Item | Kind | When | Bound | Note |
|---|---|---|---|---|
| `qld-electricity-notified-prices` | price-control | operating | some | Notified prices for standard contract customers (s 91A) |
| `tas-electricity-standing-offer-prices` | price-control | operating | some | Maximum standing offer prices (ss 40, 40AA) |
| `nt-electricity-pricing-order` | price-control | operating | some | Electricity pricing order (s 44) |
| `wa-synergy-regulated-tariffs` | price-control | operating | some | Synergy's charges set in by-laws (by-law 4) |
| taxi fare items (7) | price-control | operating | some | Maximum fares for taxis; booked rideshare not bound |
| `wa-fuel-price-commitment` | conduct | operating | all | Next-day price notified and held (reg 3) |
| `wa-poker-machine-ban` | ban | entry | some | Poker machines unlawful outside the casino (s 85(1)) |
| `sa-lotteries-commission-monopoly`, `wa-lotterywest-monopoly`, `wa-rwwa-wagering-monopoly` | cap | entry | some | Statutory monopolies held by State bodies |

**Limits.**

- **Prices not assessed.** The items record the power and the duty, not whether the regulated price or fare sits above or below what a market would set.
- **NSW** quotes are from the corpus copy of August 2023, which is not itself official.
- **Monopolies.** The three items have no requirement, because the law binds a State body rather than a business. The SA item does not cover any agreement under which a private operator runs the Commission's lotteries.
- **Responsible bodies** come from the register's existing entries for each state; the NT electricity body comes from the NT register's page for the Act.
- **Victoria** waits on the owner's uploads.

## Batch 4

*4 December 2026. Draft by Claude Code, for the owner to check (DECISIONS E-402). Drafted by AI-assisted desk research; not yet checked by a person.*

Batch 4 takes up the price controls that batch 3's screen found but could not yet log, because each needed a new family. Laws were read in their current text on the state's register. NSW laws come from the corpus copy (August 2024), and so do the SA Prices Act (July 2020) and the SA Gas Act (March 2024), because their register copies carry link codes that break quotes. The SA towing regulations were read on the SA register.

| Item | Law | What it does | Requirement inside |
|---|---|---|---|
| `wa-synergy-small-customer-franchise` | Electricity Corporations Act 2005 (WA) s 54; SWIS Prescribed Customers Order 2023 cl 3 | Western Power may not carry electricity to households or customers using under 50 MWh a year for any retailer but Synergy | `wa-electricity-retail-franchise` (new) |
| `nsw-accident-towing-fee-caps` | Tow Truck Industry Regulation 2020 (NSW) cll 44–47; Tow Truck Industry Act 1998 (NSW) s 20(2)(h) | Maximum fees for accident towing | `nsw-towing-fee-cap` (new) |
| `qld-towing-fee-caps` | Tow Truck Regulation 2024 (Qld) ss 69–75, sch 2 | Capped charges for incident, seizure and private property towing | `qld-towing-fee-cap` (new) |
| `wa-private-property-towing-fee-caps` | Road Traffic (Towing of Vehicles) Regulations 2020 (WA) regs 17, 19, 20 | $150 towing cap and daily storage caps for towing from private premises | `wa-towing-fee-cap` (new) |
| `sa-accident-towing-fee-scale` | Motor Vehicles (Accident Towing Roster Scheme) Regulations 2015 (SA) reg 41 | Accident towing fees set by a Prices Order | `sa-towing-fee-cap` (new) |
| `sa-prices-act-price-fixing` | Prices Act 1948 (SA) ss 19, 21, 25 | General power to fix maximum prices; used for accident towing | none (a power, not a duty) |
| `qld-gas-notified-prices-power` | Gas Supply Act 2003 (Qld) ss 228, 228A, 231 | Reserve power to fix retail gas prices | none |
| `sa-gas-price-determination-power` | Gas Act 1997 (SA) s 33 | Reserve power to regulate retail gas prices | none |
| `wa-petroleum-maximum-price-power` | Petroleum Products Pricing Act 1983 (WA) ss 12, 14 | Reserve power to fix maximum fuel prices | none |
| `act-fuel-price-determination-power` | Fair Trading (Fuel Prices) Act 1993 (ACT) ss 4, 5 | Reserve power to fix maximum wholesale and retail fuel prices and margins | none |
| `nsw-rice-vesting` | Rice Marketing Act 1983 (NSW) ss 51, 51A, 56 | Vesting of NSW rice; exports only by an approved buyer, which may be promised exclusivity | none |

**Marks.**

- The WA franchise marks −2 on entry and exit, −2 on competition and −1 on prices.
- Towing caps mark −1 on prices, with direction mixed, as the taxi fare caps do: the vehicle's owner does not choose the operator.
- The reserve powers mark −1 on prices, with low confidence, because whether any price is fixed under them today was not checked.
- Rice vesting marks −2 on entry and exit and −1 on competition, as the exclusive licences do.

**Coverage gaps logged** in `requirement-gaps.json`:

- **Electricity retail franchise:**
  - Not found in NSW, SA, the ACT, Tasmania and Queensland: these have full retail contestability, which the register already records. For Queensland, the note says why regional customers stay with Ergon Energy.
  - Victoria blocked.
  - NT not searched.
- **Towing fee caps:**
  - Victoria blocked (Accident Towing Services Act 2007).
  - Tasmania not found, from a search of corpus titles only.
  - The ACT and the NT not searched.

**Still to draft (a later batch):**

- Water price determinations, for Tasmania, Queensland and the other states' regulators.
- Medical and other provider fee caps in workers' compensation schemes.
- Emergency fuel powers in Queensland (Liquid Fuel Supply Act 1984) and Tasmania. They ration supply rather than fix prices, so they may not belong with price controls.

**Proposed coding for the website session** (for `rule-coding.json`):

| Item | Kind | When | Bound | Note |
|---|---|---|---|---|
| `wa-synergy-small-customer-franchise` | ban | entry | some | Only Synergy may supply small customers on the main grid (s 54(2)) |
| towing items (4) | price-control | operating | some | Capped towing fees where the owner does not choose the operator |
| `sa-prices-act-price-fixing` | price-control | operating | some | General maximum price power, used for towing |
| reserve price powers (4) | price-control | operating | some | Unused or occasionally used powers to fix prices |
| `nsw-rice-vesting` | cap | entry | some | Exports only by an approved buyer, which may be exclusive (s 51A) |

**Limits.**

- **Reserve powers.** Whether any price is fixed under the Queensland and SA gas powers, the WA and ACT fuel powers, or the SA Prices Act (apart from towing) today was not checked.
- **Rice.** Whether a vesting proclamation is in force now, and to when, was not checked.
- **Responsible bodies.** The SA and ACT bodies come from the register's existing entries and were not re-checked. NSW's Department of Primary Industries and Regional Development is a new entry in `bodies.json`.
- **Victoria** waits on the owner's uploads.

## Batch 5

*4 December 2026. Draft by Claude Code, for the owner to check (DECISIONS E-403). Drafted by AI-assisted desk research; not yet checked by a person.*

Batch 5 covers the last two kinds of price control found in batch 3's screen: water price regulation and fee caps for providers in workers' compensation schemes. Laws were read in their current text on the state's register. The NSW and SA laws come from the corpus copies (NSW, July and August 2024; SA Return to Work Act, December 2024; SA Water Industry Act, July 2020).

| Item | Law | What it does | Requirement inside |
|---|---|---|---|
| `nsw-workers-comp-health-provider-fees` | Workplace Injury Management and Workers Compensation Act 1998 (NSW) s 339 | Maximum fees for providers' reports and appearances; providers may not recover more | `nsw-workers-comp-provider-fee-cap` (new) |
| `sa-return-to-work-scales-of-charges` | Return to Work Act 2014 (SA) ss 28, 33 | Providers may not charge more than the published scales | `sa-workers-comp-provider-fee-cap` (new) |
| `nsw-ipart-water-price-determinations` | Independent Pricing and Regulatory Tribunal Act 1992 (NSW) ss 11, 18 | IPART maximum prices for government monopoly services | none (binds government monopolies) |
| `sa-escosa-water-price-determinations` | Water Industry Act 2012 (SA) s 35 | Regulator's price determinations for retail water services | none |
| `tas-water-price-determinations` | Water and Sewerage Industry Act 2008 (Tas) ss 65, 66, 68 | Regulator's price determinations for TasWater | none |
| `act-icrc-water-price-directions` | Independent Competition and Regulatory Commission Act 1997 (ACT) pts 3, 4B | ICRC price directions for Icon Water | none |
| `nt-water-pricing-orders` | Water Supply and Sewerage Services Act 2000 (NT) s 60 | Pricing orders for water and sewerage services | none |
| `wa-water-service-charges` | Water Services Act 2012 (WA) ss 123, 124 | Water service charges set by regulation | none |

**Marks.**

- Provider fee caps mark −1 on prices, with direction mixed: they hold down scheme costs but fix providers' fees.
- Independent water price regulation marks +1 on prices, because it restrains a monopoly supplier's prices, and −1 on burden, for the price reviews.
- WA, where the Government sets charges in regulations with no independent review, marks −1 on prices.
- All water items have low confidence, because their effect depends on how prices are set.

**Coverage gaps logged** for provider fee caps:

- **Not found in Queensland and WA.** A scale or table of costs limits what the insurer pays or what is compensable, but no duty on providers was found.
- **Not found in Tasmania, the NT and the ACT,** searching by pattern.
- **Victoria blocked.**

Water price regulation has no requirement, so it has no row in the gap file. In Queensland, councils set their own water prices and no state price determination for retail water was found. Victoria waits on the owner's uploads.

**Also found:**

- **ACT insurer premium caps.** The ACT caps the premiums licensed workers' compensation insurers may charge (Workers Compensation Act 1951 s 176). It is a candidate for a later item.
- **Medico-legal and legal costs.** NSW also caps doctors' medico-legal fees (s 114) and legal costs, which this batch does not draft.

**Limits.**

- **How the price is set.** The water items record who sets prices and under what power. They do not record how the prices are set or what level they sit at.
- **Responsible bodies.** These come from the register's existing entries or the registers' pages for each Act, and some were not re-checked. ReturnToWorkSA is a new entry in `bodies.json`.

## Batch 6

*7 December 2026. Draft by Claude Code, for the owner to check (DECISIONS E-404). Drafted by AI-assisted desk research; not yet checked by a person.*

Batch 6 covers the two price caps that batch 5 left over.

| Item | Law | What it does | Requirement inside |
|---|---|---|---|
| `act-workers-comp-premium-maximum-rates` | Workers Compensation Act 1951 (ACT) s 176 | Licensed insurers must not charge premiums above the prescribed maximum rates | `act-workers-comp-premium-cap` (new family `workers-comp-premium-cap`) |
| `nsw-workers-comp-health-provider-fees` (existing, extended) | Workplace Injury Management and Workers Compensation Act 1998 (NSW) s 114 | Maximum fees for medical practitioners' medico-legal reports and court appearances | `nsw-workers-comp-provider-fee-cap` (now cites ss 114 and 339) |

**Marks.**

- The premium cap marks −1 on prices, with direction mixed, because insurers still compete below the cap.
- The NSW item keeps its marks.

**Sources.**

- The ACT quote is from the current republication (R89, 14 November 2026).
- The NSW quote is from the corpus copy of July 2024.

**Coverage gaps logged** for premium caps:

- **Not found in WA, Tasmania and the NT.** These states have private insurers, and the regulator only recommends or suggests premium rates. In WA, an employer may seek a review of a premium that is at least 75% above the recommended rate (s 255), which is a soft limit, not a cap.
- **Not searched in NSW, Queensland and SA.** In these states a single public insurer sets premiums. Whether a premium set by that insurer should count as a cap was not decided.
- **Victoria blocked.**

**Proposed coding** for `rule-coding.json`:

| Item | Kind | When | Bound | Note |
|---|---|---|---|---|
| `act-workers-comp-premium-maximum-rates` | price-control | operating | some | Premiums capped at prescribed maximum rates (s 176) |

**Limits.** The prescribed ACT maximum rates are in a regulation, which is not quoted, and were not checked for whether they bind.
