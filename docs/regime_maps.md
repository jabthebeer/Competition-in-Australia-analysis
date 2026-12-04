# Regulatory maps beyond the National Construction Code

*Methods note, 2 December 2026 (DECISIONS E-601); second batch and links between maps added 4 December 2026 (E-602). Builder: `alicia/scripts/regime_maps.py`. Page: `regulatory-map.html` (E-600). Data shape: [`plan_ncc_ingestion.md`](plan_ncc_ingestion.md), section 7.*

## What was added

The regulatory map now has 11 more maps, one for each of these register regimes. First batch (2 December 2026, E-601):

| Map | Parts | Links | Principal laws | Instruments under them | Register requirements | Jurisdictions |
|---|---|---|---|---|---|---|
| Work health and safety | 92 | 95 | 15 | 17 instruments and 26 codes of practice | 33 | All 9 |
| Employment law and awards | 349 | 348 | 20 | 58 instruments and 122 modern awards | 148 | All 9 |
| Electricity and gas market regulation | 120 | 123 | 40 | 44 | 35 | All 9 |
| Health practitioner registration and facility licensing | 146 | 150 | 34 | 83 instruments and 1 code of practice | 27 | All 9 |
| Financial services, credit and prudential regulation | 277 | 279 | 27 | 217 | 32 | Cth, NSW, Qld, SA, Tas |

### Second batch (4 December 2026, E-602)

| Map | Parts | Links | Principal laws | Instruments under them | Register requirements | Jurisdictions with a principal law |
|---|---|---|---|---|---|---|
| Building licensing, approvals and the building code | 141 | 143 | 27 | 69 | 43 | All 9 |
| Environment protection licences and approvals | 115 | 114 | 20 | 71 | 23 | All 9 |
| Biosecurity | 124 | 123 | 8 | 106 | 9 | All but WA |
| Therapeutic goods and poisons | 121 | 120 | 10 | 99 | 11 | All but Vic |
| Tobacco and vape sales | 34 | 33 | 10 | 12 | 10 | All 9 (ACT and Vic added 4 December 2026, E-603) |
| Fisheries and aquaculture | 113 | 113 | 13 | 83 | 16 | All but Vic |

A jurisdiction is missing where the register does not yet cite its law for that area, not because it has none. The ACT's tobacco law was first missed this way: the ACT catalogue (built from lists saved from the register) does not include the Tobacco and Other Smoking Products Act 1927, so the gap log recorded "not found". E-603 drafted the ACT requirement from the Act and removed that gap. Victoria's was drafted the same day from Tobacco Licensing Victoria's pages (CC BY 4.0), without quoting the Act; its section number waits on the Act's text. The 5 maps of the first batch were rebuilt from the register as at 4 December 2026 and did not change.

On the tobacco and vapes map, the Therapeutic Goods Act 1989 (which regulates vapes as medicines) appears with the register's requirements but without its 78 catalogue instruments: those are on the therapeutic goods map, reached through the link between maps (`EXPAND_ELSEWHERE` in the builder).

Counts are from the built files (`data/processed/<regime>/regulatory_map.json`). They show how much of each area's law is mapped so far, not how heavy it is.

## Why these 5

We ranked the register's 74 regimes by how deep their principal-law to instrument structure is: the Acts the register cites for the regime, and the instruments in each government's legislation catalogue whose names start with one of those Acts' names. We chose the regimes with the most structure that also show something the National Construction Code map does not:

- **Work health and safety:** a national model law adopted state by state (Victoria keeps its own law), like the code. It is the closest match to the code map's purpose.
- **Electricity and gas markets** and **health practitioners:** national laws applied by each state through its own Act, with state regulations and retail or facility laws beside them.
- **Employment law:** the deepest Commonwealth structure in the register: the Fair Work Act 2009, its instruments and 122 modern awards, beside each state's long service leave law.
- **Financial services:** the largest set of Commonwealth instruments (APRA prudential and reporting standards, ASIC and AUSTRAC rules) under a few Acts.

The second batch (E-602) took the next 6 regimes by the same ranking whose laws differ between states: building licensing and approvals, environment protection, biosecurity, therapeutic goods and poisons, tobacco and vapes, and fisheries. Telecommunications and customs scored as high but are almost all Commonwealth instruments, so they were left for later. Any regime can be added by naming it in `MAPS` in the builder and `REGIME_MAPS` in `menu/regmap.py`.

## How each map is built

Each map has 5 kinds of part:

1. **The regime** (the root): its name, what it covers and how consistent it is across jurisdictions, from `regulation-register/regimes/<id>.json`.
2. **Principal laws:** the Acts named by the register records the regime lists, and the Acts its register requirements cite. A regulation a record lists as its principal instrument is treated as an instrument, not a principal law.
3. **Instruments made under a principal law:** regulations, rules, determinations, codes of practice and similar. They come from 2 places:
   - the register's own citations (a requirement citing a regulation or an award, or a record listing one); and
   - each jurisdiction's legislation catalogue (`data/processed/legislation/<state>_catalogue.csv`): every instrument whose name starts with the Act's name and then names an instrument, such as "Work Health and Safety (Mines) Regulation 2022". Amending, repealing, commencement and revocation instruments are left out.
4. **Modern awards** (employment law only), from the requirements that cite them.
5. **Register requirements** whose `regime` is the regime, each linked from the most specific law it cites.

### The basis of each link

| Link | Basis |
|---|---|
| Regime to principal law | The register record or requirement that cites the law |
| Principal law to instrument (made under) | The instrument's own words, from the Open Australian Legal Corpus v7.1.0: "made under ... the X Act", "under section ... of the X Act", or "the Act means the X Act". The two must be no more than 80 characters apart with no other Act named between them |
| Principal law to instrument (cited with) | Used when the register cites both but the instrument's text does not name the Act, or the text is not in the corpus |
| Fair Work Act 2009 to a modern award | The Act's Part 2-3, under which the Fair Work Commission makes modern awards (stated, not quoted) |
| Law to requirement | The provisions the requirement cites, with its quoted source where it quotes that law |

A catalogue instrument whose text is in the corpus but never names the Act in these ways is left out, rather than linked by name.

## Links between maps (E-602)

When the page is built, `menu/regmap.py` (`cross_link`) finds every law or instrument that is on more than one map, including the National Construction Code map, and lists the other maps on the selected part under "Also on". Choosing one opens that map at the same law. Two parts are the same law when they have the same jurisdiction and register id, or, without a register id, the same jurisdiction and title. On 4 December 2026, 34 laws were on more than one map: 20 link the building licensing map to the code map (each state's building and planning Acts and regulations), and the rest link the code map to the energy, health, therapeutic goods, tobacco, work health and safety and environment maps. A page link can also open a map directly: `regulatory-map.html#map=<map id>&node=<part id>`.

## Limits

- **Starts from the register.** A principal law the register does not cite yet is not on the map, and neither are its instruments. Maps will grow as the register grows.
- **Victoria, the ACT and the NT are not in the corpus.** Their instruments are matched by name alone (`matched: "title"`); the page says so on each one.
- **No Victorian or ACT quotes.** Those registers reserve their rights, so their instruments' links carry a locator but no quote (data licensing review, 28 November 2026, approved 2 December 2026). Every other quote is at most 300 characters.
- **Corpus date.** The corpus holds legislation as at 10 March 2025 (Commonwealth texts vary). An instrument made since, or one the corpus does not hold, is left out in the jurisdictions it covers.
- **Weak basis in a few cases.** A small number of quotes tie an instrument to the Act through a form or definition rather than its enacting words (for example a Western Australian form that says an applicant "has applied under" the Act). These are true statements in the instrument's text but are weaker than "made under".
- **Not a measure of burden.** A count of instruments says how much law sits under an Act, not how costly it is.
- **Drafts.** Like the register, every map is a draft until a person has checked it (E-145).

## Rebuilding

From `alicia/`:

```bash
uv run python scripts/fetch_oalc.py      # once per container, about 3 minutes; restores data/raw/oalc/
uv run python scripts/regime_maps.py     # all 11 maps, or name regimes to build only those
```

A rebuild keeps a map's `built_on` date when nothing else in it has changed. `fetch_oalc.py` also rewrites `data/processed/legislation/oalc_laws.csv.gz` and `data/manifests/oalc.json`; restore them with `git checkout` if the corpus revision has not changed.
