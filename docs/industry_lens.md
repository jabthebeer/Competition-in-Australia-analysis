# Industry lens (beta): methods

*6–12 November 2026 (DECISIONS E-122, E-123, E-126 to E-128, E-137, E-150). Code: `alicia/src/alicia/register/competition.py` (placing marks in columns) and `alicia/src/alicia/menu/lens.py` (the page's data); template `menu/templates/industry-lens.html`; map `alicia/src/alicia/pipeline/boundaries.py`. Tests: `alicia/tests/test_lens.py`.*

## Layout (14 November 2026, DECISIONS E-181)

The picker and a summary sit at the top. The summary opens with the industry's businesses and entry rate in the state. Below are 4 tabs, the business's own view first:

| Tab | Holds |
|---|---|
| Its market | Structural market conditions |
| Its requirements | Laws for this industry (list or business journey); the effect of each law on competition, opening on the laws particular to the industry |
| Who it answers to | Regulatory overlap: levels of government in each regime, and who does what |
| Pain points | Pain points; the view across states, folded away while comparisons between states are shelved (E-161) |

This replaces the order set in E-150, described under "Pain points and regulatory overlap" below. The sections themselves are unchanged.

## What the page shows

The user picks an ANZSIC **division**, then, optionally, one of its **classes**, and a state or territory (10 November 2026, E-126).

- **Division only:** every law that applies to any class in the division. Each is tagged with the classes it applies to; a tag is a button that opens that class alone. A law that reaches every class in the division, or every industry, says so instead of listing them. The market figures are for the whole division in the state (CABEE summed over its classes).
- **Division and class:** the class's own view, with no tags.

The address keeps the choice (`#division=H&class=4511&state=NSW`, with `&council=31000` when a council area is chosen); older `#class=` links still work. For the chosen classes, the page lists:

- **Requirements** (`regulation-register/requirements/`) whose reach covers the class and that apply in the state: Commonwealth ones (unless limited to other states), the state's own, and its councils' requirements, where recorded (one council's only, when a council area is chosen);
- **Register items** (`regulation-register/records/`) about the class, at the Commonwealth or in that state, except those repealed or replaced. Items about a division, subdivision or group reach every class in it; economy-wide items with no industries reach every class.

A register item whose framework assessment rates its reach **economy-wide** appears for every industry: directly where it names the industry, and as an indirect effect elsewhere (shown as "Economy-wide, indirect", and hidden with the other indirect items when the user asks). Examples are insurance duty, planning and zoning, and insolvency reforms (10 November 2026, E-127).

**Reading the table** (10 November 2026, E-128). The laws are one list, not grouped under Commonwealth, state and council headings. Each law starts with a tag for its level of government: *Commonwealth*, the state or territory's name, or *Council* and the council's name. Above the table:

- **Level of government** chips show or hide Commonwealth, state or territory, and council laws; at least one stays on. The tallies follow the filter.
- **Sort by:** level of government (Commonwealth, then state, then council; the default), most negative first or most positive first (by the framework total), or title.

A requirement that names a register *setting* about the same law (payroll tax, occupational licensing, Australia Post's reserved service) stands for it, so the setting is not listed twice. Laws with no material effect are hidden unless the user asks for them.

## What the law says: quotes and links to the provision (15 November 2026, E-163)

The owner asked why each law linked to a JSON file, and whether a law could open at its provision, with a view on hover.

- **The record link.** Each item's "How it is coded" link now opens its row on Register data (`register-data.html#q=<id>`), not its JSON file on GitHub. The register still keeps each item as one JSON file; Register data shows it as a row.
- **A law's name** opens the law at the provision quoted. On a screen with a mouse, hovering over the name, or moving to it with the keyboard, shows a preview of the provision and the words quoted.
- **What the law says** (a button under the law's name) opens a card in place, for touch and keyboard. The card lists every quoted source for the requirement, with:
  - the provision;
  - the words quoted (up to 600 characters);
  - how it was checked and the date it was read;
  - the link.

- **Who administers it** (a button beside "What the law says", added 16 November 2026, E-165) opens a card listing each body that administers the requirement:
  - the body's name, linked to its website where `bodies.json` has one;
  - what it does (sets the rules, licenses, approves, inspects, collects or funds) and its level of government;
  - the provision that names it, quoted (up to 320 characters), with a link to the provision.

  All 860 administration entries in the register carry a quoted source.
- **Pain points** (E-165) now quote the law first, from the register: the first quoted provision of the laws behind the pain point, with a link to it. "What the law says" opens every quoted provision behind the card (up to 12 laws), and "Who administers it" every body. What reviews found follows, labelled "What others found". A card about a regime with no requirement for the industry yet says that no law is quoted.

**Links.** They are built when the site is built (`alicia/src/alicia/register/source_links.py`) from each source's address, provision and quote. Each kind was tested in a browser on 15 November 2026:

| Where the source is | Link | Tested |
|---|---|---|
| Queensland and Tasmanian registers | To the section (`#sec.52`, `#GS6@EN`) | Lands on the section |
| NSW register | To the section (`#sec.15`), the same system as Queensland | Not tested: the register refuses automated requests |
| Modern awards and ABLIS | To the words quoted (a text fragment of the longest plain run of words, leaving out clause numbers and list markers) | Lands on the words (4 of 4 sampled) |
| Federal Register of Legislation | The law's page | A text fragment does not land: the page draws its text after loading |
| ACT and NT PDFs | A download; the card names the page (from `scripts/source_pages.py`) | The registers send their PDFs as downloads, so a page link has no effect |
| Other PDFs | To the page (`#page=N`) | — |
| WA (Word documents) and Victoria (in-force pages) | The law's page on its register | — |
| SA (RTF documents) | A download | — |

A provision with no section number in its locator (a schedule clause, for example) opens the law's page rather than a phrase, which could match the table of contents first.

On 15 November 2026 the lens's 712 quoted sources link as follows: 142 to the section, 168 to the words quoted, 6 to a PDF page, 277 to the law's page and 119 to a download. `tests/test_source_links.py` checks the rules and that every link belongs to its source.

## Pain points and regulatory overlap (12 November 2026, E-150)

The page's aim is to give governments regulatory pain points they can act on: duplicated or overlapping administration, and laws that differ between states or councils. It leads with them. In order, after the picker:

1. **Summary.** Laws particular to the industry; laws for every business (the baseline); the bodies involved, by level of government; laws where two bodies share a job; and problems reviews have found in the regimes covering the industry.
2. **Pain points.** One card per problem, ranked (owner, 12 November 2026):
   - 30 points: a problem documented by a review in a sector regime whose coverage includes the industry;
   - 20 points: a flag on one of the industry's own requirements (two bodies doing the same job, several levels of government, or differing between states or councils);
   - 10 points: a problem documented in a cross-cutting regime, such as employment law;
   - 5 more for duplication, Commonwealth–state overlap, several agencies, or two bodies doing the same job.

   Every card names the responsible bodies by level of government: for a requirement, from its `administration` entries (methods rule 13); for a regime, from the bodies in its requirements for the industry, or else from the regime's layers. A card for a review problem quotes its source; a card for a register flag says it rests on the register's links. Each gives the register's recommendations about the regime, or else the usual remedy for that kind of problem.
3. **Regulatory overlap.**
   - **Levels of government in each regime:** the regimes covering the industry (and any its requirements belong to), placed by the levels with a part in each, from the regime's layers in the chosen state and the bodies in its requirements. Choosing a regime shows who does what in it, the problems reviews found and the register's recommendations.
   - **Who does what:** functions (sets the rules, licenses, approves, inspects and enforces, collects, funds) by level of government, with the bodies doing each and the number of laws. A cell is marked where two or more bodies do the same business-facing job for the same law. The grid shows the industry's own laws, or all laws with the baseline.
4. **Laws for this industry.** The requirements particular to the industry, with their bodies and flags. The baseline is collapsed and counted by regime. A **business journey** view sorts the same laws by when they bite: start (before trading), hire, operate, grow (past a threshold) and exit, from each requirement's triggers.
5. **Across states.** Each state and council family reaching the industry, with its status in each state or territory: applies, recorded for other industries only, a logged gap (methods rule 12), or not recorded. It is a shell for now: after the state batches it is to compare the versions (fees, thresholds, terms and regulators).

The framework table ("Effect of each law on competition") and the market figures follow, unchanged.

**Rules for the flags.** A requirement is flagged *same job, two bodies* where two or more bodies do the same business-facing function for it (`overlaps()`); *several levels of government* where its bodies sit at more than one level; and *differs between states* (or councils) where its family has a version in two or more jurisdictions. Flags describe the register's links. They are not findings that a law is excessive or that an overlap is unjustified.

## Every law is marked against the productivity framework

The marks come from the ALICIA productivity impact framework (v1.0, [`productivity_framework.md`](productivity_framework.md)): eight drivers, each marked from −2 (major harm) to +2 (major gain) with a reason, against the same market without the law.

- **Register items** carry their existing framework assessments.
- **Requirements** were marked against the framework on 7 November 2026, all 159 of them (`assessment` on each file):
  - Where the register already assesses the same law, the requirement uses its marks and evidence, so the two agree. This applies to payroll tax and Australia Post's reserved letter service; the security licence takes the occupational licensing setting's labour mark.
  - The rest follow the marking guide. Examples:
    - a licence or registration needed before trading: entry and exit −1;
    - a licence that narrows who may do the work: labour and skills −1;
    - ongoing paperwork, inspections and fees: regulatory burden −1;
    - portable long service leave: labour and skills +1 (entitlements move with the worker) against regulatory burden −1;
    - trading-hours and licence conditions on liquor: competition −1;
    - working with children checks that are not valid across states: market integration −1.
  - Four small obligations have **no material effect** (the framework's mark 0): business name registration, keeping employee records, Single Touch Payroll and the spam consent rules. Their summary says why.
  - All requirement marks are drafts at low confidence (reasoning and desk research), unless they come from a register assessment with higher confidence.

## Placing marks in the three columns

Each mark goes in the column of the market players it acts through. The labels and the plain-words effects are shared with Legislative levers influencing competition, which tags each item with the position it most affects (11 November 2026, E-137):

| Column | Question | Drivers placed there |
|---|---|---|
| Entrants | Does it change how easily new businesses can start up, or enter from other states and countries? | Entry, exit and scale-up; Trade and market integration |
| Existing competitors | Does it change existing businesses' costs, or their ability and incentive to compete, invest and grow? | Competitive pressure; Regulatory burden; Labour mobility and skills; Capital deepening; Innovation; Price and tax signals |
| Monopolies and oligopolies | Does it shelter monopolies and oligopolies from rivals, or expose them to more competition? | Competitive pressure; and entry marks of ±2 |

Each cell also says what its effect means in plain words, for example "Harder to start up or enter" or "Shelters monopolies and oligopolies from rivals". The sign is the effect on productivity and competition, not on the firms: sheltering the largest players is negative.

**Most affects** (Legislative levers influencing competition): the position whose marks weigh most, that is, with the largest sum of absolute marks placed there. A tie names each. Because the regulatory burden, labour, capital, innovation and price marks all go to existing competitors, that position is the one most often named; the tag tells most about entry barriers and the shelter of the largest players.

Three refinements:

- **Bans, caps and exclusive rights.** An entry-exit mark of −2 or +2 is a ban, cap or exclusive right on entry, or its removal (the framework's marking guide). It shelters or exposes the incumbents, so it also lands with monopolies and oligopolies. An example is Australia Post's reserved letter service.
- **A mark can name its column** (`positions` on the mark) where the usual place would mislead:
  - the entry-exit marks about growing past a payroll or GST threshold go to existing competitors (14 register marks and the requirements that mirror them);
  - a cost only the largest firms bear, such as the $100 million modern slavery threshold, goes to monopolies and oligopolies.
- **A cell adds up its marks.** It is positive or negative by the total, and mixed when marks of both signs meet. It is shown darker when any mark is ±2, and lists each mark with its driver and reason. The overall framework mark (the sum of all marks), its band and the main driver are shown with the law.

The columns describe market positions, not firm sizes: "monopolies and oligopolies" means market power, and "existing competitors" means the firms already in the market, among which fixed costs weigh most on the smaller ones. Public data cannot show which firms in a class hold it (class-level concentration is not published; firm-level data such as BLADE are restricted).

## Market structure (7 November 2026, E-125)

Above the laws, a **Structural market conditions** section, and figures at the top of each column's tile. Each figure carries its level, year and source, because no public source gives market shares for one class in one state ([feasibility note](market_structure_feasibility.md)).

| Column | Figure | Level | Source |
|---|---|---|---|
| Entrants | Entries in the latest financial year as a share of businesses operating at its start; closures likewise | Class × state | ABS CABEE |
| Existing competitors | Businesses with 1–199 employees, and with none, at the end of the latest year | Class × state | ABS CABEE |
| | Share of sales and service income earned by businesses with fewer than 200 employees | Division, Australia | ABS *Australian Industry* (8155.0), Table 5 |
| Monopolies and oligopolies | Businesses with 200 or more employees, and their share of sales | Class × state; division, Australia | ABS CABEE; ABS 8155.0 Table 5 |
| | The four largest firms' share of sales in the division's industries (sales-weighted mean), latest year | Division | RBA RDP 2025-05 (Hambur and Freestone), from BLADE |

The charts:

- **Businesses and sales by size.** Two bars, cut into fewer than 20 employees (including none), 20–199 employees, and 200 or more. One bar is the share of businesses (class × state); the other is the share of sales (division, Australia).
- **Entry and exit rates.** Each year from 2007-08 (class × state).
- **The division's four-firm share.** 2002 to 2019, the sales-weighted mean and the median industry.

The page builds these from `data/processed/abs_cabee/class_state_fy.parquet` and the ingested 8155.0 and RBA files (`lens.market()`). `test_lens.py` recomputes them from the same files by a separate route.

**Limits of these figures.**

- Counts of businesses are not market shares.
- Sales by size and concentration describe the whole division across Australia, not the class in the state.
- Firms with 200 or more employees are the largest firms, not necessarily an oligopoly.
- The RBA series stops at 2019.
- Finance and insurance is not in the ABS size table.
- The ABS perturbs small counts, so rates for small industries are noisy.
- CABEE counts each business once, in one state, so a firm trading in several states appears in only one.

Regulators' published market shares (ACCC inquiries, PC reports) are to be added later as a cross-check of these figures (owner, 7 November 2026).

## Limits

- **Coverage is thin and uneven.**
  - Laws on every business are recorded for every industry.
  - Industry-specific requirements cover the families drafted so far (the calibration's and phase C batch 1). Each reaches every class its law covers (E-127), but many industries have no industry-specific law recorded yet.
  - Councils: as of 14 December 2026, requirements are recorded for 112 Western Australian and 73 Queensland council areas, and one or two in Victoria, South Australia, Tasmania and the Northern Territory.

  A short list means *not yet recorded*, not *no regulation*. The page says when no industry-specific requirement has been recorded for the chosen industry.
- **Drafts.** Every requirement, register item and mark was drafted by AI-assisted desk research and is not yet checked.
- **The framework weighs productivity and competition only.** It does not count a law's benefits to safety, consumers or the environment. A red cell says a law adds cost or shelters incumbents, not that it should go.
- **Placing marks is mechanical.** The driver-to-column table is a convention. A mark that acts through more than one group needs its own `positions`.
- **Requirement marks are rough.** Most requirements carry one or two −1 marks (an entry condition, compliance burden). Differences in how hard a licence is to get, or how large the burden is, are not yet captured.
- **Pain points rest partly on published reviews.** Until the register is complete, many cards come from reviews (often Productivity Commission benchmarking), some years old. Once all the data is in, the register is to be the source of truth and reviews secondary evidence (owner, 12 November 2026).
- **No compliance costs yet.** The page cannot rank burdens by size or set costs against outcomes. Scoping this is shelved (owner, 12 November 2026).
- **Indirect effects.** Register items marked as affecting an industry indirectly are included by default; the page can hide them.

## Council areas and SA4 regions (14 December 2026, DECISIONS E-800)

After the state, the user can pick a **council area** (LGA, 2021 boundaries). The list puts first the council areas whose laws the register records, with the number of council requirements; the rest are marked "No council laws recorded yet". That means not yet read, not that the council has none. Choosing one:

- keeps the Commonwealth and state laws, and shows that council's own requirements only;
- names the **SA4 region** that holds most of the area's residents, and how many regions the area spans;
- adds a chart to the Its market tab: businesses in the division in the council area at 30 June, 2021 to 2025, with their share of all businesses in the area and the employee jobs in the latest year.
- adds a second card for the **wider region** (its main SA4; E-801): the unemployment rate in each calendar year from 2012, employed persons and the unemployment rate in the latest month (ABS modelled estimates, all industries), and businesses and employee jobs in the division across the SA4, with the council area's share where it lies in one SA4.

**The council map** (E-802). Below the pickers, the lens draws the chosen state's council areas. Each area is a button: picking it chooses that council, and picking it again clears it. The map shades the areas by either:

- the council laws recorded for the chosen industry (none, 1–2, 3–5, 6–10, 11 or more). None recorded may mean the council's laws have not been read yet;
- businesses in the division at June 2025 (ABS Data by Region), in quartiles of the state's council areas.

"Capital city" zooms to the council areas whose main SA4 is in the Greater Capital City. Boundaries are the ABS's generalised 2021 council areas (`pipeline/boundaries.py`, `build_councils`), drawn state by state and simplified further. Lord Howe Island and the Christmas and Cocos Islands are left out.

**How the SA4 is found.** The ABS publishes no SA4-to-council file. `pipeline/geo.py` (`build_sa4_lga`) sums 2021 Census usual residents over mesh blocks, the building block of both geographies, using the ABS allocation files for each mesh block's SA4 and council area. The result, `data/processed/geo/sa4_lga_2021.csv`, is exact for 2021 residents. 461 of 548 council areas sit wholly in one SA4; Brisbane spans 7. A council area with no residents (unincorporated areas) is left out of the picker.

**Limits.**

- Business counts for council areas are published only for divisions, as stocks at 30 June: no classes, sizes, entries or exits. With a class chosen, the chart shows its division.
- Counts are of businesses at their main address, so a business trading in several council areas is counted in one.
- Residents stand in for where businesses are when an area spans SA4s.
- Council coverage is uneven: most recorded council areas are in Western Australia and Queensland. The picker shows which areas have laws recorded.
- The wider-region card (E-801) uses the ABS's modelled labour force estimates for the SA4 (Regional Labour Force, table MLF1). They are model outputs, not counts, and cover all industries: the ABS stopped employment by SA4 and industry (table RQ1) from November 2025. The Labour Force regions combine Western Australia's Outback North and South (2021 SA4s 510 and 511) into one region.
- The region's businesses and jobs by division are its SA2s summed, so they carry the ABS's perturbation of each SA2's small counts.

## Later features (owner, 6 November 2026)

To be built only when the owner asks:

- **A structural economic conditions chart for council areas and regions.** Partly built: the council area chart (E-800).
- **Council-level features on the map.** Built: the council map (E-802).

## Adding to it

New requirements and register items appear on the page at the next site build, with no code change. A requirement must carry a framework assessment, which `alicia validate` checks. The workflow is in [`regulation-register/requirements/README.md`](../regulation-register/requirements/README.md).
