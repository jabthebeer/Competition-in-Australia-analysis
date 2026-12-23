# ALICIA: Australian Legislation Impact on Competition Industry Analysis

A public-data toolkit for assessing how Australian legislation, regulatory settings and other barriers affect productivity and competition (the Python package and command are `alicia`; it was called `regimpact`, then `alcia` (ALCIA), until 18 October 2026). Every item in the register is marked against the [productivity impact framework](../docs/productivity_framework.md). The econometric foundation it was first built for ([scoping note](../docs/econometric_foundation_scoping.md), [evaluation design](../docs/impact_evaluation_design.md)) is archived.

> Unofficial research tooling. Not an Australian Government product.

## Status (28 October 2026)

**Website overhaul (14 November 2026, E-159).** Each page now has an end goal and is being rebuilt, in phases, to open with the figures that answer it ([plan](../docs/plan_site_overhaul.md)). Done so far: a one-line nav with short labels and one Beta badge, one page width, and a new Home page (`menu/home.py`) whose four headline figures are worked out from the other pages' data and checked by `tests/test_home.py`. Structural competitive conditions is in six tabs (E-160): an Overview with a scorecard of 5 figures (`menu/figures.py`, checked by `tests/test_scorecard.py`) and 3 findings, then Business entry, Concentration, Profits and mark-ups, Industries by state, and Economic backdrop. Legislative levers opens on an Overview of the biggest barriers (E-180): each rule that applies today is classed Major, wide; Major, narrow; or Minor from its marks and the businesses it reaches (`menu/exposure.py`, checked by `tests/test_exposure.py`). The Industry lens is in 4 tabs, the business's view first, and Regulatory overview by industry is a page of its own (`menu/overview.py`; E-181). Register data (`menu/registerdata.py`; E-184) shows how every item is coded. Framework version 2.0 (E-185) scores each rule's severity from coded facts (`register/severity.py`; the register's laws and policies are coded in `regulation-register/rule-coding.json`) and classes it Severe; Major, wide; Major, narrow; or Minor. The direction the site is taking, own evidence first and framework version 2, is in [`docs/plan_policy_tool.md`](../docs/plan_policy_tool.md) (E-161).

**Website restructured (11 November 2026, E-135).** The nav groups the pages by what they are for: *Top down* (Structural competitive conditions, formerly The state of competition in Australia; Legislative levers influencing competition, formerly the legislation menu), *Bottom up* (Industry lens; Regulatory overview by industry, coming soon) and *About* (Framework; a new Methodology page, `menu/methodology.py`). Every page but the archive says (beta), with a tip that it is a work in progress. Economic conditions is now the end of the competition page, and `conditions.html` forwards there. The Policy costing tab is archived: the Pages workflow no longer builds it, and no page links to it. Website text follows the Australian Government Style Manual (`.claude/skills/alicia-house-style/`).

**Industry lens (beta) (6 November 2026, E-122; rebuilt 23 December 2026, E-803).** Where rules on business are duplicated, restrictive or hard to follow, and which department is responsible for each: a map of Australia that opens from states to council areas, over a searchable table with the most severe first, and market charts once an industry is chosen. It is built from the register as it stands ([methods](../docs/industry_lens.md); `menu/lens.py`, `menu/lens_rows.py`, `register/responsibility.py`). Requirements added later appear on it automatically; how to add them: [`regulation-register/requirements/README.md`](../regulation-register/requirements/README.md).

**Productivity framework (28 October 2026, E-87 to E-90 and E-92).** The legislation menu now assesses every register item against a productivity impact framework: eight drivers of productivity, each marked from −2 to +2, with an overall mark, a main driver, a reach and a confidence rating (`src/alicia/register/framework.py`; [methods note](../docs/productivity_framework.md)). All 234 items are assessed (drafts): 173 reforms, 54 existing settings and 7 non-legislative barriers. The menu shows each item's assessment beside summary statistics for its industries; the econometric sections moved, unchanged, to the econometric archive (`archive.html` and the evaluation pages). The register review and the candidates still to add are in [`register_review_framework.md`](../docs/register_review_framework.md).

**Who is responsible, and what changed since (29 October 2026, E-94).** Every item names the departments, agencies and regulators responsible for it, from a registry of 105 bodies (`regulation-register/bodies.json`, `register/bodies.py`), and 29 items record later changes to their law or setting (`history`; `register/timeline.py`). The menu filters by department (including its agencies), marks items that were repealed or replaced, and shows each item's responsible bodies and a timeline of its changes ([methods note](../docs/responsibility_and_history.md)). 

**What government could do (29 October 2026, E-95).** 65 recommendations, drawn from Australian and international reviews and research, cover 199 of the 255 items (`regulation-register/recommendations/`, `register/recommendations.py`). Each gives the action in plain English, who would act and the evidence, quoted word for word; items without one say why. The menu shows them in each item and in a Recommendations view ([methods note](../docs/recommendations.md); review sheet `docs/review/recommendations_review.csv`).

**Regulatory complexity by industry (29 October 2026, E-96).** 61 regulatory regimes, each with the tiers of government that license, approve, inspect or collect under it and how consistent it is across states, mapped to every ANZSIC class (`regulation-register/regimes/`, `register/regimes.py`). Per class: how many regimes and government parties a business deals with, where tiers overlap and where rules vary by state, and 55 evidenced issues of duplication, inconsistency between states, unclear guidance or complexity, each quoting its source. The menu tags items with their regimes' issues, shows a diagram of which tiers do what in each item, and has an Industries view of all 506 classes; the Framework page explains the method ([methods note](../docs/industry_regulation.md); `data/processed/industry_regulation/`).

**Change of direction (22 October 2026, E-75).** Retrospective evaluation is paused. The register and its hypotheses stay and become part of the product. The next build was a **Policy costing** tab on the website (archived 11 November 2026, E-135): a regulatory burden costing under the OIA framework, and a productivity and competition costing that turns a policy brief into productivity and GDP effects by channel, with ranges and sources ([plan](../docs/forward_plan_policy_costing.md)). Parked: a literature review for each register record ([P-1](../docs/parked_items.md)). Plan approved 22 October 2026 (E-77). **P0–P3 done**:<br>• the policy brief schema;<br>• the Policy costing tab on the website;<br>• the costing parameters (`alicia costing-params`, 16 sources, refreshed daily; [data dictionary](../docs/costing_parameters.md));<br>• the evidence library.

The table below is the state of the retrospective work when it was paused.

| Part | What it does | Status |
|---|---|---|
| Productivity framework | Eight drivers, a −2 to +2 marking guide, bands, main driver, reach, confidence, overlap rules (`register/framework.py`); the website's Framework page; `alicia framework` writes the methods note | Done (v1.0, 28 Oct 2026) |
| Register of changes | One validated record per reform, existing setting or non-legislative barrier per jurisdiction, each with its framework assessment, in [`regulation-register/`](../regulation-register/) | 255 draft records (102 from the [gap scan](../docs/legislation_gap_scan.md), 63 from the [framework review](../docs/register_review_framework.md), 21 from the regulatory complexity work, E-97), none reviewed yet; review sheet `docs/review/framework_assessments_review.csv` |
| Effective-date gatherer | Reads assent, commencement and version dates from the legislation registers and checks each record's effective date against them | Commonwealth, Qld, Tas, ACT, WA and NT automated; Victoria version dates only; NSW and SA blocked (sourced dates only) |
| Timing | Maps a commencement onto financial years and quarters, with the partly exposed first period | Done |
| Evaluability screen | Rates each change high, medium or low for public-data evaluation, with reasons | Done (rules stated in `menu/screen.py`) |
| Legislation menu (Legislative levers influencing competition) | One interactive HTML page (`menu/explorer.py`): the register's items and the requirements the Industry lens shows, in one vocabulary with the lens (E-137); what weighs on productivity by main driver, split into laws and policies, requirements and non-legislative barriers; filters by main driver, overall mark, the market position most affected (entrants, existing competitors, monopolies and oligopolies), type, jurisdiction, reach, status and industry; list, scorecard and timeline; each item's market positions and assessment, the requirements inside it, then summary statistics for its industries (`menu/industry.py`) and its sources | Done (28 Oct 2026; requirements added 11 Nov 2026) |
| Econometric archive | Off the website since 11 November 2026 (E-136): `alicia site --archive` still builds it, but the live site doesn't, and no page links to it. The previous menu, unchanged (`menu/archive.py`, `archive.html`): search and filters (including **Evaluated**), list, adoption timeline, record details, and a **Results** view. Each evaluation opens with plain-language **key insights**, then **in depth**: what was done, the econometric model (equations, terms, estimand, identifying assumption, inference), estimated effects and year-by-year charts. Each evaluation also has its own full-width page (`evaluation-<id>.html`), opened by double-clicking it or from its "Open as a page" link | Done |
| Evaluation results | One validated file per evaluation in [`regulation-register/evaluations/`](../regulation-register/evaluations/), written from the analysis outputs by each analysis's builder script and checked against them by the tests | 20 evaluations covering 34 records: 12 current, 8 archived (superseded by the Phase 5 re-evaluations, kept and shown in a folded section). The menu lists evaluations newest first. Every current evaluation has regression tables in the academic layout, on its page and in [`econometric_tables.md`](../docs/econometric_tables.md) and [`.tex`](../docs/econometric_tables.tex) (`alicia tables`) |
| Outcome panels | CABEE entry and exit by ANZSIC class, state and size (2007-08 to 2024-25, 15 releases stitched); CPI by capital city (ABS Data API); state retail output and pay per worker | Done |
| Data pipeline | Connectors that write one common panel format, sorted by ANZSIC code and place: Retail Trade (monthly, class or subgroup × state), Labour Force EQ06 (employment and hours, group × state, quarterly), Data by Region (division × SA2 and LGA), ABN Bulk Extract and ASIC registers (monthly, postcode, industry inferred from names), City of Melbourne CLUE (class × small area), postcode-to-ASGS concordance; a coverage catalogue that matches every record to the finest data available ([feasibility note](../docs/data_pipeline_feasibility.md)) | Built; Internet Vacancy Index is a parser for hand-downloaded files (site not reachable here) |
| Estimators | Two-way fixed effects, event study, blinding, comparison-state and industry placebos, planted-effect simulations (`evaluate/did.py`); stacked difference-in-differences for several or staggered treated states (`evaluate/stacked.py`); the on-off design for one late jurisdiction (`evaluate/stagger.py`) | Done |
| Macroeconomic controls (forward plan Phase 1) | State Accounts GVA by division × state (FY1990–2025); state final demand and household consumption; Labour Force; population; Wage Price Index; building approvals; national GVA by division; Business Indicators; RBA commodity prices. Written to `data/processed/controls/` and kept out of the outcome catalogue (`pipeline/controls.py`, `pipeline/abs_state_accounts.py`) | Done |
| Panel estimators (forward plan Phase 2) | Saturated state × industry, industry × period and state × period fixed effects; clustered errors; restricted wild cluster bootstrap; imputation (Borusyak, Jaravel and Spiess); Callaway–Sant'Anna (doubly robust); synthetic DiD and synthetic control; generalised synthetic control; matrix completion; conformal and placebo randomization inference; Rambachan–Roth sensitivity bounds; shift-share and measured controls (`evaluate/panel.py`, `synth.py`, `cs.py`, `honest.py`, `covariates.py`; [methods note](../docs/methods_panel_estimators.md)) | Built and tested on simulations; R cross-check written, not yet run (deferred) |
| Power study (forward plan Phase 3) | Blinded: for each evaluable reform, including the new families, the no-effect spread and smallest detectable effect of each estimator layer on business entry and exit rates (`run.py`) and on CPI prices by capital city (`prices.py`), under four placebo families: industries (or CPI classes), states, fake dates, and both (`analyses/power_study/`; [results](../docs/power_study.md)) | Done |
| Specification runner (forward plan Phase 4) | One JSON specification per evaluation in `specs/` (records, outcomes, cohorts or windows, estimators, placebo pools, stages, design constants), read by the analysis code; `alicia spec run` re-runs the stages and checks every output is byte-identical; the registered estimate runs only after the design is committed (`src/alicia/runner/`; [note](../docs/specification_runner.md)) | Done: the four earlier analyses and the two Phase 5 specifications |
| Website | `alicia site` builds a landing page (`index.html`: two views, **Top down** and **Bottom up**; the Bottom up view links the **Industry lens** (`industry-lens.html`, E-122) and shows *Regulatory overview by industry* as coming soon until the build writes it), **Legislative levers influencing competition** (`menu.html`), the **Framework** and **Methodology** pages, and **Structural competitive conditions** (`growth.html`: first GVA, employment, productivity and business entry and exit by division × state, with the selected industry's productivity; then concentration, business entry, what barriers to entry earn, GSP and where the barriers to entry are, each under a heading that follows the data; E-108; and the **economic conditions**: the control series, profitability and market power, once their own page, E-135. Since E-160 these sections sit in six tabs, opening on an Overview with a scorecard). Each section picks any span of years with a slider, and each chart downloads as an Excel workbook (a native Excel chart, its numbers, and its sources with links and licences). The competition page compares each industry with six similar economies (a column in the industries table, a chart by industry, and peer bands and a comparison card for the selected industry; E-107), for Australia or the selected state (E-110), with a Compare with menu to add the OECD median or single economies (E-111); the selected industry's productivity, output and jobs charts show an index, a level or growth each year (E-112). The nav groups the pages (Top down, Bottom up, About) and every page but the archive says (beta) (E-135). With `--costing`, it adds the archived **Policy costing** tab built from `regulatory-burden-tool/` (`npm run build:site`); the live site is built without it | Done; published by the Pages workflow on merge to main and daily, after refreshing the parameters data from the publishers' latest releases |
| Barriers to entry and profitability | Grattan Institute's 2017 charts recreated from public data (`menu/competition.py`): a barriers-to-entry classification of ANZSIC classes (`barriers.py`, `data/barriers.json`); entry and exit by barriers group and state (CABEE, employing businesses by default); company return on equity, super-normal profit and mark-ups by sector and group, with a user-set cost of equity (ATO Company Table 4, `pipeline/ato_company.py`; RBA 10-year bond yield); concentration and mark-ups by division (RBA RDP 2025-05). [Methods and limitations](../docs/methods_competition_charts.md) | Done (25 Oct 2026) |
| International benchmarking (P0 to P3) | Comparing Australia with similar economies ([plan](../docs/forward_plan_international_benchmarking.md)): 16 common industry groups with every ANZSIC class assigned from the ABS correspondence to ISIC Rev. 4 ([note](../docs/international_industry_groups.md)); OECD STAN value added and World Bank WDI for the 38 OECD members; a similarity ranking and the approved core peer group ([note](../docs/international_peers.md)). `alicia international`, `international/` | P0 to P2 done (E-102 to E-105): core peer group approved; connectors for OECD business demography, size structure, STAN volumes and hours, quarterly entries, PMR, STRI and FDI RRI for all members, and US BDS ([coverage](../docs/international_data_coverage.md)); every measure harmonised by group and rated for comparability ([methods](../docs/methods_international_benchmarks.md)); the benchmark engine and flag rule, cross-checked in R ([benchmarks](../docs/international_benchmarks.md), E-106); P4: the comparisons on the website (E-107), by state (E-110); Australia's output, jobs and productivity rebuilt from the ABS after STAN's Australian years and jobs were found not to line up (E-109). The policy menu is paused |
| First case | Perth trading-hours deregulation (2010, 2012): blinded robustness review, pre-analysis plan and results ([review](../docs/robustness_review_wa_trading_hours.md), [plan](../docs/pap_wa_trading_hours.md), [results](../docs/results_wa_trading_hours.md)) | Done: no detectable effect on entry or exit; grade Moderate |
| High-evaluability batch | The other 16 high-rated records as seven reforms, one plan, stacked difference-in-differences ([plan](../docs/pap_high_evaluability.md), [results](../docs/results_high_evaluability.md)) | Done: no detectable effects; three not identified |
| Perth weeknight re-evaluation | The 2010 weeknight step alone, with business counts by place (Perth vs regional WA), monthly turnover and hours ([plan](../docs/pap_wa_weeknight_2010.md), [results](../docs/results_wa_weeknight_2010.md)) | Done: no detectable effect; grade Moderate |
| Phase 5 re-evaluations and new families | One engine for every case in a specification (`analyses/phase5/`): the eight earlier evaluations re-run with the power study's layers and the latest data, and the first evaluations of fuel price reporting and e-conveyancing. Every estimator layer reported side by side; each re-evaluation supersedes and archives its earlier evaluation ([plan](../docs/pap_phase5.md), [results](../docs/results_phase5.md)) | Done: no detectable primary effects; three not identified; precision up 18–53%; a significant Victorian fares fall traced, after unblinding, to January 2015 public transport fare changes. Checked after unblinding (not pre-registered): a confounder scan and robustness variants ([scan](../docs/confounder_scan.md), [robustness](../docs/robustness_phase5.md)); the due-diligence plan is in [`due_diligence.md`](../docs/due_diligence.md) |
| NQF in WA | The National Quality Framework around WA's seven-month delay, with the on-off design (`evaluate/stagger.py`): monthly childcare exits and entries (ABN), child care prices (CPI), employment ([plan](../docs/pap_childcare_nqf_wa.md), [results](../docs/results_childcare_nqf_wa.md)) | Done: no detectable early effect; grade Moderate |

## Setup

Requires Python 3.11 or later and [uv](https://docs.astral.sh/uv/).

```bash
cd alicia
uv sync
uv run pytest              # offline tests (116)
uv run ruff check src tests scripts analyses
uv run python analyses/wa_trading_hours/design_review.py   # blinded design review (downloads ABS data on first run)
uv run python analyses/wa_trading_hours/estimate.py        # registered estimation (--blind for the dry run)
uv run python analyses/wa_trading_hours/posthoc.py         # checks added after unblinding (not pre-registered)
uv run python analyses/wa_trading_hours/figure.py          # event-study figure for the results
uv run python analyses/wa_trading_hours/evaluation.py      # write the register's evaluation file from the outputs
uv run python analyses/high_evaluability/run.py --blind    # batch design stage (outcomes hidden); without --blind: the registered run
uv run python analyses/high_evaluability/evaluations.py    # batch evaluation files
uv run python analyses/wa_weeknight_2010/design_review.py # weeknight re-evaluation: blinded design stage
uv run python analyses/wa_weeknight_2010/estimate.py      # registered run (--blind for the dry run)
uv run python analyses/wa_weeknight_2010/evaluation.py    # its evaluation file
uv run python analyses/childcare_nqf_wa/design_review.py  # NQF in WA: blinded design stage
uv run python analyses/childcare_nqf_wa/estimate.py       # registered run (--blind for the dry run)
uv run python analyses/childcare_nqf_wa/paths.py          # display paths, then evaluation.py
```

## Commands

```bash
uv run alicia validate                    # check every register record (schema, framework assessment, ANZSIC codes and names, CPI classes, responsible bodies, history links) and evaluation
uv run alicia menu                        # list items with their overall mark and main driver
uv run alicia menu --driver labour --kind setting   # filter by main driver and kind of item
uv run alicia menu --jurisdiction nsw --direction weakening
uv run alicia menu --industry 4623        # ANZSIC code or prefix
uv run alicia menu --body cth-dcceew      # items a department (with its agencies) or a regulator is responsible for
uv run alicia recommendations --record nsw-payroll-tax   # what government could do, with sources; --body, --kind, --csv
uv run alicia industries --class 4520                    # regimes a pub deals with; --division, --csv
uv run alicia show nsw-rideshare-2015     # one record in full, with its screen
uv run alicia families                    # multi-jurisdiction reforms in date order
uv run alicia dates cth-uct-penalties-2023      # effective date, checked against the register
uv run alicia dates --all --json > ../regulation-register/reports/effective_dates_YYYY-MM-DD.json
uv run alicia dates --all --offline       # sourced dates and timing only, no network
uv run alicia explorer -o menu.html --dates ../regulation-register/reports/effective_dates_2026-10-15.json
uv run alicia explorer -o menu.html --standalone   # full HTML document for opening locally
uv run alicia site -o ../site --dates ../regulation-register/reports/effective_dates_2026-10-15.json   # menu, framework, archive, growth and conditions pages
uv run alicia framework -o ../docs/productivity_framework.md   # the framework as a methods note (a test keeps it in sync)
uv run python scripts/assessment_sheet.py   # review sheet of every assessment (--check validates a completed one)
uv run python scripts/register_summary.py   # tables of the register by main driver, band, kind and reach
uv run alicia methods -o ../docs/evaluation_methods.md   # key insights and methods of every evaluation, as Markdown
uv run alicia pipeline build              # build every outcome panel (downloads ~1.5 GB on first run, mostly the ABN extract)
uv run alicia pipeline build abs_lfs asic  # or named sources; see BUILDERS in cli.py
uv run alicia pipeline build abs_state_accounts controls   # State Accounts and the macroeconomic controls
uv run alicia pipeline build ato_company   # ATO company tax statistics by industry (barriers-to-entry and profitability charts)
uv run alicia international all            # industry groups, OECD and World Bank data, US BDS, peers, coverage, harmonised inputs
uv run python analyses/panel_crosscheck/write_reference.py # reference panel for analysis/crosscheck_panel_estimators.R
uv run python analyses/power_study/run.py                   # Phase 3 power study, business counts (blinded; about an hour)
uv run python analyses/power_study/prices.py                # Phase 3 power study, CPI prices (blinded)
uv run alicia spec list                   # evaluation specifications (specs/*.json)
uv run alicia spec run wa-trading-hours-weeknight-2010-new-data   # re-run every stage; check outputs are byte-identical
uv run alicia pipeline catalogue          # re-summarise the panels in data/processed/catalogue.json
uv run alicia data nsw-lockout-2014       # which panels can measure a change, at what industry level and place
```

`alicia dates` reports, for each change:

- the effective date (the record's primary commencement);
- the first exposed and first full financial year, with the share of the first year exposed;
- the first full quarter;
- a status:
  - **confirmed**: a register date matches;
  - **differs**: the register states commencement dates and none matches;
  - **unconfirmed**: nothing readable to compare;
  - **not-commenced**;
- every issue found, for example an assent date that disagrees with the register.

## How effective dates are read

| Register | Method | Notes |
|---|---|---|
| Commonwealth (legislation.gov.au) | REST API: title record (assent or making date, registration, repeal); the s 2 commencement table in the as-made Word document; for an amending law, the start of each compilation of the principal law that cites it | An amending Act's effective date is read per schedule, from the principal's compilations |
| Queensland | As-made XML; for a principal Act, its legislative-history XML | Amending Acts are checked through their principal Act |
| Tasmania | Amendment commencement table (JSON) searched by title | |
| ACT | Landing page: notified date and commencement table | 10-second spacing (robots.txt) |
| WA | Act page (assent) and "History of this Act" table | Commencement free text parsed per segment |
| NT | As-assented page | Needs the as-assented link in the record |
| Victoria | In-force version dates | Assent and commencement are in documents the site asks robots not to fetch |
| NSW, SA | Not read | Both block automated requests; records rely on sourced dates |

Requests carry a descriptive User-Agent, are spaced per host, are retried on timeouts and server errors, and are cached in `alicia/.cache/` for seven days (not committed). See [`SOURCES.md`](SOURCES.md) for licences and attribution.

## Layout

```
alicia/
  src/alicia/
    register/      schema.py (record and assessment model), framework.py (the productivity impact framework),
                   catalogue.py (load, filter, families), evaluation.py (results model)
    legislation/   frl.py (Commonwealth), states.py (states and territories), gather.py (reconcile),
                   adapters.py (routing), http.py (polite fetching), cache.py, text.py (dates, Word tables)
    menu/          explorer.py + templates/explorer.html (the legislation menu), industry.py (industry statistics),
                   templates/home.html (the landing page, built by growth.py),
                   framework.py + templates/framework.html (the Framework page), archive.py + templates/archive.html
                   (the econometric archive and evaluation pages), screen.py (evaluability, archive only),
                   growth.py + templates/growth.html (Structural competitive conditions, in tabs; also the nav and
                   `alicia site`), figures.py (headline figures for Home and the scorecard), home.py (Home),
                   site.css, charts.js (charts and tabs), xlsx.js (Excel export),
                   methodology.py + templates/methodology.html (the Methodology page), competition.py (barriers-to-entry
                   and profitability data)
    outcomes/      cabee.py (entries and exits), abs_series.py (ABS workbooks, CPI Data API), productivity.py
    pipeline/      schema.py (common panel format), store.py (raw, processed, manifests), coverage.py (catalogue and
                   matching to records), sources.py (registry), one module per connector (abs_cabee, abs_retail,
                   abs_lfs, abs_regional, geo, abr_abn, asic, clue, jsa_ivi, abs_state_accounts), controls.py
                   (macroeconomic controls), names.py (industry from names), concord.py (Retail Trade groupings),
                   abs_api.py (ABS Data API client), abs_tsw.py (ABS time series workbooks),
                   ato_company.py (ATO company tax statistics by industry)
    evaluate/      did.py (single-treated-unit DiD, placebos, simulations), stacked.py (several or staggered treated units),
                   stagger.py (one late jurisdiction: the on-off design), panel.py (saturated fixed effects, wild
                   cluster bootstrap, imputation, randomization inference), covariates.py (measured state controls)
    runner/        spec.py (specification format), run.py (runs stages, checks outputs, pre-registration guard)
    barriers.py    barriers-to-entry groups of ANZSIC classes, after Grattan Institute (2017), from data/barriers.json
    timing.py      financial years and quarters
    anzsic.py, cpi.py, data/   bundled ABS classifications (CC BY 4.0)
    cli.py
  specs/           one JSON specification per evaluation (read by the analysis code and the runner)
  analyses/        one folder per case: design review code and results (wa_trading_hours/); panel_crosscheck/ writes
                   the reference panel for the R cross-check; power_study/ (Phase 3, blinded)
  (panels are written to ../data/processed/<source>/, raw downloads to ../data/raw/<source>/, manifests to ../data/manifests/)
  scripts/         regenerate bundled data; record test fixtures; import desk-research drafts; export the schema
  tests/           offline tests; fixtures are real register responses
```

## Ground rules

- **No invented data.** Every date in a record has a source URL. Test records are labelled illustrative.
- **Draft until reviewed.** Records from desk research stay `draft` until a person has checked them.
- **Hypotheses, not findings.** The direction (enhancing or weakening) and the framework marks are judgements about likely effects, not estimates or findings.
- **Public data only.** No BLADE microdata, and no confidential proposals in the register.

Decisions are logged in [`DECISIONS.md`](DECISIONS.md).
