# Industry lens (beta): methods

*23 December 2026 (DECISIONS E-803 to E-806). This version replaces the page's 4 tabs (E-122 to E-181), at the owner's design. The council areas, wider regions and council map (E-800 to E-802) stay. Code: `alicia/src/alicia/menu/lens.py` (the page's data), `menu/lens_rows.py` (each lens's rows), `register/responsibility.py` (who is responsible for each law); template `menu/templates/industry-lens.html`. Tests: `alicia/tests/test_lens.py`, `test_responsible_departments.py`. How each law's marks are placed by market position is now in [`market_positions.md`](market_positions.md).*

## What the page is for

It shows where rules on business are duplicated, restrictive or hard to follow, and which department could change them. A map of Australia sits above a searchable table, most severe first. The reader chooses:

1. a **lens**: Duplication, Restrictiveness or Complication, each in its own colour;
2. an **industry** (ANZSIC division) and, if they want, a **subindustry** (ANZSIC subdivision; the page has 86). The Complication lens needs an industry first;
3. a **place**: Australia, a state or territory, then a council area.

The address keeps the choice, for example `#lens=res&division=H&subdivision=45&state=QLD&council=31000`. Older links with `#class=4511` open on that class's subindustry.

| Part | What it shows |
|---|---|
| Map | Australia by state, or one state by council area. The shade is how much the lens finds there |
| Table, Australia | One row for each finding: severity, title and responsible department, then a cell for the federal rule and for each state |
| Table, one state | The same rows with the federal rule, the state's rule and the councils' side by side. The department responsible leads each cell |
| Market charts | Last on the page, and only once an industry is chosen: business sizes, entry and exit, the 4 largest firms' sales, and the council area and its region |

Every table and chart downloads as an Excel file.

## The rules behind it

The page reads the register when the site is built, so rules added later appear without a code change.

- **Requirements** (`regulation-register/requirements/`): all of them.
- **Settings** (`regulation-register/records/`): laws and policies in force that restrict entry or prices and have no requirement of their own. A setting that a requirement already stands for is not listed twice.

A rule shows for an industry if its reach covers at least one class in it. Rules that reach every industry are hidden until the reader asks for them, because they do not tell industries apart.

## The 3 lenses

The points below are **Claude's proposals and are not yet reviewed by the owner.** They put rows in order. They do not measure cost, and a high rating does not mean that a rule is unnecessary. In every lens, high is 5 points or more, medium 3 or 4, and low 1 or 2.

### Duplication

Two or more governments, or several bodies, regulating the same thing.

| Finding | Points | Comes from |
|---|---:|---|
| The same business meets a federal and a state rule for the same activity | 5 | A desk review of pairs (`overlap-reviews.json`), verdict "overlap" |
| Some businesses meet both | 3 | The same review, verdict "partial overlap" |
| Federal and state bodies both administer one federal rule | 3 | The rule's `administration` entries |
| A council permit sits on top of a state rule for the same business | 3 | 3 matches made by Claude, not reviewed: hostels and boarding houses, food vans and stalls, kennels and dog breeding |
| 2 levels of government do a similar job in one area | 2 | The regulatory regime's layers |
| Each state, or each council, writes its own version of one rule | 1 | The requirement families |

Then:

- up to 2 more where an official review documents the duplication (1 if it has been partly fixed), only in the states the review covers;
- 1 more where the rows cover 6 or more of the 8 states and territories;
- 2 more where several bodies do the same job, unless the finding already counts it;
- 1 less where a desk review found that the federal and state rules mostly cover different ground.

**"Same job" needs evidence.** It means that one rule names both bodies, or that a review found the overlap. Otherwise the page says "similar jobs" and adds no points. The reason: when 70 pairs of federal and state rules in the same areas were compared, 55 turned out to cover different activities. A body that only sets the rules is not counted.

### Restrictiveness

Rules that prohibit or inhibit what a business does: bans and caps, price controls, licences, approvals and registrations. The score is the register's own severity score, out of 8 ([methods](productivity_framework.md); `register/severity.py`): up to 5 for the kind of rule, 2 if it applies before trading starts, and 1 if it binds every business in the industry.

**Bans rated as caps.** The register codes 9 families as a licence, a standard or "other" although their text bans, caps or reserves something, and 4 although they set a price (`AS_CAP` and `AS_PRICE` in `lens_rows.py`). Pharmacy ownership and exclusive lottery licences are examples. This page rates them as caps or price controls. The register's coding is unchanged. Gaming machine caps stay as coded (owner, E-407).

### Complication

Areas where rules are unclear, conflict, or involve many bodies. A row is a regulatory regime with at least one problem that a review documents and that has not been fixed.

| Problem | Points |
|---|---:|
| Vague guidance; complex or often-changing rules | 3 each |
| Rules that conflict between governments; rules that vary by state or council; many agencies | 2 each |
| The problem has been partly fixed since | −1 |
| The states write their own versions | 1 |
| All 3 levels of government are involved | 1 |

Where no review mentions the agencies but the register shows several bodies doing the same job, that scores 2. Council permits are the exception to "documented by a review": they rest on ALICIA's own comparison of 18 councils, and the page says so.

### The map

- **Duplication:** the number of rows where a federal rule and the state's own rule both appear.
- **Restrictiveness:** the number of state rules rated high.
- **Complication:** the points of the state's rows, added up.
- A state with fewer than half as many rules in the register as the middle state is hatched and reads "not read yet", rather than looking lightly regulated. At present that is Victoria, whose register blocks downloads.
- For council areas, the shade is the number of council rules the lens finds. A council whose laws have not been read is hatched.

## Who is responsible for each law

**The page names a department, not a minister** (owner, 23 December 2026). Ministers delegate to their departments, and the aim is for a reader to know who could act. The minister is second, in the department's card.

Each government publishes a list of who administers which Act. `alicia/scripts/act_administration.py` reads them into [`act_administration.csv`](../data/processed/legislation/act_administration.csv), and asks the Federal Register of Legislation for each federal law the register cites. Sources, dates and licences are in [`responsible-departments.json`](../regulation-register/responsible-departments.json) and [`data/SOURCES.md`](../data/SOURCES.md).

| Government | The list names | Department comes from |
|---|---|---|
| Federal | Departments | The Federal Register of Legislation |
| Qld, WA, Tas, NT | Departments and ministers | The list itself |
| NSW, Vic, SA | Ministers only | A second official document that places the minister's portfolio in a department |
| ACT | Not loaded | The ACT's register refuses downloads, so the page names no department for ACT laws |

How a law is matched:

1. an Act by its name and year;
2. a regulation, code or order by the Act it is made under;
3. a federal law by its register id;
4. otherwise by an alias recorded in `responsible-departments.json`, such as an Act that has been renamed.

Where several departments hold parts of an Act, the one that holds most of it comes first and the card lists the rest. A federal law with several departments leads with the one the register says sets the rules.

**Limits.**

- The NSW list is as at 24 January 2025, the newest copy that could be read. Later changes are not in it.
- Victoria announced new departments on 1 December 2026 and the changes are staged. The page uses the General Order of 4 December and its supplement of 21 December.
- In NSW, Victoria and South Australia, a minister can have several departments. `responsible-departments.json` records which one was chosen for each Act and why.
- One NT minister (Essential Services) shares 4 rules and has no department in the list, so the card names the minister.

## What the law says

Clicking a rule opens a card with the provision, its words (up to 260 characters), who administers it and a link that opens the law. With a mouse, hovering shows the same card.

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

## Market charts

They appear only when an industry is chosen, and only at the bottom (owner, 23 December 2026). Each carries its level, year and source, because no public source gives market shares for one industry in one state ([feasibility note](market_structure_feasibility.md)).

| Chart | Level | Source |
|---|---|---|
| Businesses and sales by size | Businesses: subindustry by state. Sales: industry, Australia | ABS Counts of Australian Businesses (CABEE); ABS *Australian Industry* (8155.0), Table 5 |
| New businesses and closures, each year from 2007–08 | Subindustry by state | ABS CABEE |
| Sales made by the 4 largest firms, 2002 to 2019 | Industry, Australia | RBA RDP 2025-05 (Hambur and Freestone), from BLADE |
| Businesses in the council area | Industry by council area | ABS Data by Region |
| The wider region: unemployment, businesses and jobs | Statistical area level 4 (SA4) | ABS Regional Labour Force, table MLF1; ABS Data by Region |

CABEE publishes classes. Industry, subindustry and Australian figures are sums of them, and rates are worked out from the summed counts, so they can differ slightly from the ABS's own totals. `test_lens.py` recomputes the figures from the same files by a separate route.

**Limits.**

- Counts of businesses are not market shares. Firms with 200 or more employees are the largest firms, not necessarily an oligopoly.
- Sales by size and concentration describe the whole industry across Australia, not the subindustry or the state.
- The RBA series stops at 2019. Finance and insurance is not in the ABS size table.
- The ABS alters small counts to protect confidentiality, so rates for small industries are noisy.
- CABEE counts each business once, in one state.
- Council figures are published only for industry divisions, as stocks at 30 June: no subindustries, sizes, entries or exits.
- The Labour Force figures for SA4s are model outputs for all industries. The ABS stopped employment by SA4 and industry (table RQ1) from November 2025. The Labour Force regions combine WA's Outback North and South (SA4s 510 and 511).

**How the SA4 is found.** The ABS publishes no SA4-to-council file. `pipeline/geo.py` (`build_sa4_lga`) sums 2021 Census usual residents over mesh blocks, the building block of both geographies, using the ABS allocation files for each mesh block's SA4 and council area. The result, `data/processed/geo/sa4_lga_2021.csv`, is exact for 2021 residents. 461 of 548 council areas sit wholly in one SA4; Brisbane spans 7. A council area with no residents (unincorporated areas) is left out of the picker.

The council map's boundaries are the ABS's generalised 2021 council areas (`pipeline/boundaries.py`, `build_councils`), drawn state by state and simplified further. "Capital city" zooms to the council areas whose main SA4 is in the Greater Capital City. Lord Howe Island and the Christmas and Cocos Islands are left out.

## Limits of the page

- **Drafts.** Every rule, rating and match was drafted by AI-assisted desk research. A person has not checked them.
- **Coverage is uneven.** A blank cell means that no rule is recorded, not that there is none. Council rules cover some council areas only, and 20 kinds of permit. Planning schemes and zoning are not in the register yet.
- **Points are ordinal.** They sort rows. A row with 6 points is not twice as severe as one with 3.
- **No benefits.** The page does not weigh what a rule does for safety, consumers or the environment.
- **No costs.** Compliance costs are on Legislative levers ([methods](compliance_costs.md)).

## What the rebuild left out

These were on the page until 23 December 2026: the 4 tabs; the view of a single ANZSIC class (506 classes; the page now stops at subindustries); each law's framework marks by market position (still on Legislative levers); the business journey; the pain point cards; and the quoted provision that names each administering body (still on Register data). The methods for them are in this file's history.
