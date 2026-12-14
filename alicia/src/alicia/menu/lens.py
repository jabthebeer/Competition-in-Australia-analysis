"""The Industry lens (beta): pick an ANZSIC class and a state, and see the laws that apply to it, marked against the
productivity impact framework and placed by the market position each effect acts through: entrants, existing
competitors, and monopolies and oligopolies. The wording is shared with Legislative levers influencing competition
(``register/competition.py``; DECISIONS E-137).

Since 12 November 2026 (DECISIONS E-150) the page leads with regulatory pain points and overlap: who administers each
requirement (``administration``, methods rule 13), the regimes it belongs to with their layers and documented issues,
and each state family's presence across the eight states, including the gaps logged for it.

The page is built from the register as it stands, so every requirement or register item added later appears on it
without code changes: requirements (``regulation-register/requirements/``) by their reach, and register items
(``regulation-register/records/``) by their industries. How each is coded is in ``register/competition.py``; the
methods note is ``docs/industry_lens.md``.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path

from ..register import competition as C
from ..register.catalogue import default_register_dir
from ..register.framework import DRIVERS, MARK_LABELS
from ..register.recommendations import load_recommendations
from ..register.regimes import BUSINESS_FACING, CONSISTENCY_LABELS, FUNCTION_LABELS, ISSUE_LABELS, load_regimes
from ..register.requirements import KIND_LABELS, TRIGGER_LABELS, Requirement, load_requirements, reach_classes
from ..register.schema import ChangeRecord
from ..register.source_links import deep_link

PAGE = ("industry-lens.html", "Industry lens (beta)")
ROOT = Path(__file__).resolve().parents[4]
CLASSES = ROOT / "data" / "processed" / "anzsic" / "anzsic2006_classes.json"
MARKS = ROOT / "data" / "processed" / "anzsic" / "class_marks.csv"
MAP = ROOT / "data" / "processed" / "geo" / "ste_2021_map.json"
COUNCIL_MAP = ROOT / "data" / "processed" / "geo" / "lga_2021_maps.json"
# SA4s in each Greater Capital City (ASGS 2021), for the council map's zoom to the capital (DECISIONS E-802).
CAPITAL_SA4 = {
    "NSW": [str(c) for c in range(115, 129)],
    "VIC": [str(c) for c in range(206, 215)],
    "QLD": ["301", "302", "303", "304", "305", "310", "311", "313", "314"],
    "SA": ["401", "402", "403", "404"],
    "WA": ["502", "503", "504", "505", "506", "507"],
    "TAS": ["601"],
    "NT": ["701"],
    "ACT": ["801"],
}
STATES = (
    ("NSW", "New South Wales"),
    ("VIC", "Victoria"),
    ("QLD", "Queensland"),
    ("SA", "South Australia"),
    ("WA", "Western Australia"),
    ("TAS", "Tasmania"),
    ("NT", "Northern Territory"),
    ("ACT", "Australian Capital Territory"),
)
CLASS_MARKS = {
    "government": "Mainly government",
    "npish": "Mainly non-profit institutions serving households",
    "households": "Households, not businesses",
}
DEFAULT = ("H", "", "NSW")  # Accommodation and Food Services, all classes: calibration classes with laws at every tier
REPO_MAIN = "https://github.com/jabthebeer/Competition-in-Australia-analysis/blob/main/"
# The stage of a business's life at which each trigger bites, for the journey view.
STAGES = ("start", "hire", "operate", "grow", "exit")
TRIGGER_STAGE = {
    "entry": "start",
    "first-employee": "hire",
    "employees": "grow",
    "payroll": "grow",
    "turnover": "grow",
    "revenue": "grow",
    "assets": "grow",
    "quantity": "grow",
    "activity": "operate",
    "ongoing": "operate",
    "exit": "exit",
}


def classes() -> list[dict]:
    rows = json.loads(CLASSES.read_text("utf-8"))["rows"]
    marks = {}
    if MARKS.exists():
        with MARKS.open(encoding="utf-8", newline="") as fh:
            marks = {r["class"]: r["mark"] for r in csv.DictReader(fh)}
    return [
        {
            "code": r["class"],
            "name": r["class_name"],
            "division": r["division"],
            "group": f"{r['group']} {r['group_name']}",
            "subdivision": f"{r['subdivision']} {r['subdivision_name']}",
            "definition": r["definition"],
            "mark": CLASS_MARKS.get(marks.get(r["class"], ""), ""),
        }
        for r in rows
    ]


def _compact(value):
    """Drop empty fields (None, empty lists and strings, False) to keep the embedded data small."""
    if isinstance(value, dict):
        # Identity and length tests, not ==, so that 0 (a mark total) is kept while False is dropped.
        return {k: _compact(v) for k, v in value.items() if not (v is None or v is False or v in ([], ""))}
    if isinstance(value, list):
        return [_compact(v) for v in value]
    return value


def divisions() -> dict[str, str]:
    return {r["division"]: r["division_name"] for r in json.loads(CLASSES.read_text("utf-8"))["rows"]}


def _law(law) -> dict:
    return {"title": law.title, "id": law.register_id, "url": str(law.register_url) if law.register_url else None}


def _source(s) -> dict:
    return {"title": s.title, "publisher": s.publisher, "url": str(s.url), "locator": s.locator}


CHECKED = {
    "register-text": "Quoted from the official register's text",
    "document": "Quoted from the official register's document",
    "corpus-copy": "Quoted from the Open Australian Legal Corpus copy of the law",
    "web-page": "Quoted from the web page",
}
QUOTE_CHARS = 600


def cite(s, law_ids: tuple[str, ...], chars: int = QUOTE_CHARS) -> dict:
    """A quoted source for the hover card: what it says, where, and a link to the provision (source_links.py)."""
    link = deep_link(str(s.url), s.locator, s.quote, law_ids)
    quote = " ".join((s.quote or "").split())
    if len(quote) > chars:
        quote = quote[: quote.rfind(" ", 0, chars)] + " …"
    return {
        "title": s.title,
        "publisher": s.publisher,
        "locator": s.locator,
        "quote": quote,
        "checked": CHECKED.get(s.checked, ""),
        "accessed": s.accessed.isoformat() if hasattr(s.accessed, "isoformat") else s.accessed,
        "href": link["href"],
        "how": link["how"],
        "linkText": link["text"],
    }


ADMIN_QUOTE_CHARS = 320


def administration(q: Requirement, bodies: dict[str, dict] | None = None) -> list[dict]:
    """Who administers the requirement and what each does, with the body's website and the quoted provision that names
    it (for the "Who administers it" card); without administration entries, the bodies named in administered_by, with
    the function unknown."""
    names = bodies or {}
    if q.administration:
        law_ids = tuple(x.register_id or "" for x in q.laws)
        out = []
        for a in q.administration:
            site = next((names[b]["url"] for b in a.bodies if names.get(b, {}).get("url")), None)
            out.append(
                {
                    "who": a.who,
                    "fn": a.function,
                    "tier": a.tier,
                    "note": a.note,
                    "site": site,
                    "src": [cite(s, law_ids, ADMIN_QUOTE_CHARS) for s in a.sources[:1]],
                }
            )
        return out
    return [
        {"who": names.get(b, {}).get("name", b), "tier": q.tier, "site": names.get(b, {}).get("url")}
        for b in q.administered_by
    ]


def requirement_row(q: Requirement, settings: dict[str, ChangeRecord], bodies: dict[str, dict] | None = None) -> dict:
    # A requirement that names a setting record (the same law in force) stands for it on the page.
    setting = next((r for r in q.records if r in settings), None)
    reach = []
    for r in q.reach:
        cls = reach_classes(r)
        reach.append(
            {
                "classes": "all" if r.scope == "all" and not r.exclude else cls,
                "activities": list(r.activities),
                "condition": r.condition,
                "legalForms": list(r.legal_forms),
                "inStates": list(r.in_states),
            }
        )
    folder = "cth" if q.tier == "cth" else (f"local/{q.lga}" if q.tier == "local" else q.jurisdiction.lower())
    return {
        "id": q.id,
        "type": "requirement",
        "tier": q.tier,
        "jurisdiction": q.jurisdiction,
        "council": q.lga_name,
        "lga": q.lga,
        "title": q.title,
        "what": q.what,
        "kind": KIND_LABELS[q.kind],
        "triggers": [TRIGGER_LABELS[t.type] for t in q.triggers],
        "laws": [_law(law) for law in q.laws],
        "source": _source(q.sources[0]),
        # Every quoted source, for the hover card (owner, 15 November 2026).
        "cites": [cite(s, tuple(x.register_id or "" for x in q.laws)) for s in q.sources],
        "reach": reach,
        "marks": C.placed_marks(q.assessment),
        "framework": C.summary(q.assessment),
        "setting": setting,
        "related": [r for r in q.records if r != setting],
        "reachConfidence": q.confidence,
        "councilsAdminister": q.administered_by_councils,
        "family": q.family,
        "regime": q.regime,
        "admin": administration(q, bodies),
        # Business-facing functions done by more than one body for this requirement (methods rule 13).
        "overlap": q.overlaps() or None,
        "stages": sorted({TRIGGER_STAGE[t.type] for t in q.triggers}, key=STAGES.index),
        "file": f"regulation-register/requirements/{folder}/{q.id}.json",
    }


def record_row(r: ChangeRecord) -> dict:
    first = r.dates.commenced[0].date if r.dates.commenced else None
    return {
        "id": r.id,
        "type": "record",
        "kind": r.kind,
        "tier": "cth" if r.jurisdiction == "CTH" else "state",
        "jurisdiction": r.jurisdiction,
        "title": r.title,
        "what": r.summary,
        "since": first.isoformat() if first else None,
        # An economy-wide item may list no industries: it reaches every class.
        "industries": [{"code": i.anzsic, "exposure": i.exposure} for i in r.industries] or "all",
        "laws": [
            {"title": i.title, "id": i.register_id, "url": str(i.register_url) if i.register_url else None}
            for i in r.instruments
        ],
        "sources": [str(u) for u in r.direction_sources],
        "marks": C.placed_marks(r.assessment) if r.assessment else [],
        "framework": C.summary(r.assessment) if r.assessment else None,
        # Assessed as economy-wide: it reaches every industry, directly where listed and indirectly elsewhere.
        "economyWide": bool(r.assessment and r.assessment.reach == "economy-wide"),
        "file": f"regulation-register/records/{r.id}.json",
    }


def regimes(reqs: list[Requirement]) -> list[dict]:
    """Each regime with the ANZSIC codes it covers, its layers (who does what, at which tier and where), the issues
    reviews have documented (with the first piece of evidence), and the register's recommendations about it: those
    that apply to the regime's register items or to the items its requirements cite."""
    recs = load_recommendations().recommendations
    cited: dict[str, set[str]] = {}
    for q in reqs:
        if q.regime:
            cited.setdefault(q.regime, set()).update(q.records)
    out = []
    for g in load_regimes().regimes:
        items = set(g.records) | cited.get(g.id, set())
        out.append(
            _compact(
                {
                    "id": g.id,
                    "name": g.name,
                    "scope": g.scope,
                    "consistency": g.consistency,
                    "anzsic": list(g.coverage.anzsic),
                    "exclude": list(g.coverage.exclude),
                    "layers": [
                        {"tier": x.tier, "fn": x.function, "who": x.who, "jur": list(x.jurisdictions)} for x in g.layers
                    ],
                    "issues": [
                        {
                            "tag": i.tag,
                            "what": i.what,
                            "jur": list(i.jurisdictions),
                            "status": i.status,
                            "pub": i.evidence[0].publisher,
                            "year": i.evidence[0].year,
                            "title": i.evidence[0].source,
                            "url": str(i.evidence[0].url) if i.evidence[0].url else None,
                            "quote": i.evidence[0].quote,
                        }
                        for i in g.issues
                        if i.status != "addressed"
                    ],
                    "recs": [{"id": r.id, "title": r.title} for r in recs if items & set(r.applies_to)],
                }
            )
        )
    return out


def gaps() -> dict[str, dict[str, str]]:
    """Logged gaps in the state families (methods rule 12): family, then jurisdiction, then status."""
    path = default_register_dir() / "requirement-gaps.json"
    out: dict[str, dict[str, str]] = {}
    for g in json.loads(path.read_text("utf-8"))["gaps"] if path.exists() else []:
        out.setdefault(g["family"], {})[g["jurisdiction"]] = g["status"]
    return out


def payload(
    records: list[ChangeRecord], requirements: list[Requirement] | None = None, repo_base: str | None = None
) -> dict:
    repo = repo_base or REPO_MAIN
    reqs = requirements if requirements is not None else load_requirements().requirements
    settings = {r.id: r for r in records if r.kind == "setting"}
    live = [r for r in records if r.ended is None]
    bodies = {b["id"]: b for b in json.loads((default_register_dir() / "bodies.json").read_text("utf-8"))}
    rows = [
        _compact(row) for row in [requirement_row(q, settings, bodies) for q in reqs] + [record_row(r) for r in live]
    ]
    geo = json.loads(MAP.read_text("utf-8"))
    return {
        "page": PAGE[1],
        "positions": [
            {
                "id": p,
                "label": C.POSITION_LABELS[p],
                "question": C.POSITION_QUESTIONS[p],
                "drivers": [DRIVERS[d]["short"] for d, ps in C.DRIVER_POSITIONS.items() if p in ps],
            }
            for p in C.POSITIONS
        ],
        "effectPhrases": C.EFFECT_PHRASES,
        "markLabels": {str(k): v for k, v in MARK_LABELS.items()},
        "classes": classes(),
        "divisions": divisions(),
        "states": [{"code": c, "name": n} for c, n in STATES],
        "map": {"viewBox": geo["viewBox"], "areas": geo["areas"], "source": geo["source"], "licence": geo["licence"]},
        "rows": rows,
        "regimes": regimes(reqs),
        "gaps": gaps(),
        "functions": FUNCTION_LABELS,
        "businessFacing": list(BUSINESS_FACING),
        "issueLabels": ISSUE_LABELS,
        "consistencyLabels": CONSISTENCY_LABELS,
        "market": market(),
        "councils": councils(),
        "localMarket": local_market(),
        "regions": regions(),
        "councilMap": council_map(),
        "default": {"division": DEFAULT[0], "class": DEFAULT[1], "state": DEFAULT[2]},
        "counts": {
            "requirements": len(reqs),
            "records": len(live),
            "laws": sum(1 for r in live if r.kind != "barrier"),
            "barriers": sum(1 for r in live if r.kind == "barrier"),
            "ended": len(records) - len(live),
            "industrySpecific": sum(1 for q in reqs if not any(r.scope == "all" for r in q.reach)),
        },
        "repo": repo,
        "built": dt.date.today().isoformat(),
        "sources": {
            "anzsic": json.loads(CLASSES.read_text("utf-8"))["source"],
            "map": geo["url"],
        },
    }


CABEE = ROOT / "data" / "processed" / "abs_cabee" / "class_state_fy.parquet"
AUS_INDUSTRY = ROOT / "data" / "processed" / "costing" / "sources" / "abs_australian_industry.json"
RBA = ROOT / "data" / "processed" / "costing" / "sources" / "rba_hf2025.json"
SIZE_BANDS = ("non-employing", "1-19 employees", "20-199 employees", "200+ employees")


def _int(v):
    return None if v is None or v != v else int(v)


def _pct(num, den, digits: int = 1):
    if den is None or den != den or not den or num != num:
        return None
    v = round(100 * num / den, digits)
    return int(v) if v == int(v) else v


def market() -> dict:
    """Market structure for the lens, from three authoritative public sources, each at the finest level published:

    - ``cabee``: for every class and state, entry and exit rates each financial year (entries and exits as a share of
      businesses operating at the start of the year), the latest year's counts, and businesses by employment size at
      the end of the latest year (ABS CABEE);
    - ``sizeSales``: for each division, Australia, sales and service income by employment size in the latest year
      (ABS Australian Industry, 8155.0, Table 5; finance and insurance is not in the table);
    - ``top4``: for each division, the four largest firms' share of sales in its industries (sales-weighted mean and
      median), 2002 to 2019 (RBA RDP 2025-05, from BLADE).

    Counts of businesses are not market shares; the page labels each figure with its level and year."""
    import pandas as pd

    from .growth import SOURCES

    d = pd.read_parquet(
        CABEE, columns=["measure", "industry_level", "industry_code", "geo_code", "breakdown", "period", "value"]
    )
    d = d[d.industry_level == "class"]
    periods = sorted(d.period.unique())
    years = [p.year for p in periods]
    latest = periods[-1]
    tot = d[d.breakdown == ""].pivot_table(
        index=["geo_code", "industry_code", "period"], columns="measure", values="value"
    )
    sizes = d[(d.breakdown != "") & (d.measure == "businesses_end") & (d.period == latest)].pivot_table(
        index=["geo_code", "industry_code"], columns="breakdown", values="value"
    )
    states: dict[str, dict] = {}
    for (geo, cls), g in tot.groupby(level=[0, 1]):
        g = g.droplevel([0, 1]).reindex(periods)
        entry = [_pct(e, s) for e, s in zip(g.get("entries", []), g.get("businesses_start", []), strict=True)]
        exit_ = [_pct(e, s) for e, s in zip(g.get("exits", []), g.get("businesses_start", []), strict=True)]
        last = g.loc[latest]
        band = sizes.loc[(geo, cls)] if (geo, cls) in sizes.index else None
        states.setdefault(geo, {})[cls] = [
            entry,
            exit_,
            [_int(band.get(b)) for b in SIZE_BANDS] if band is not None else None,
            [_int(last.get(m)) for m in ("businesses_start", "entries", "exits", "businesses_end")],
        ]
    # The same measures for each division in each state, from the sum of its classes (CABEE publishes classes; the
    # ABS's own division totals can differ slightly, because small counts are perturbed).
    div_of = {r["class"]: r["division"] for r in json.loads(CLASSES.read_text("utf-8"))["rows"]}
    d = d.assign(division=d.industry_code.map(div_of))
    dtot = d[d.breakdown == ""].pivot_table(
        index=["geo_code", "division", "period"], columns="measure", values="value", aggfunc="sum"
    )
    dsizes = d[(d.breakdown != "") & (d.measure == "businesses_end") & (d.period == latest)].pivot_table(
        index=["geo_code", "division"], columns="breakdown", values="value", aggfunc="sum"
    )
    divisions: dict[str, dict] = {}
    for (geo, div), g in dtot.groupby(level=[0, 1]):
        g = g.droplevel([0, 1]).reindex(periods)
        band = dsizes.loc[(geo, div)] if (geo, div) in dsizes.index else None
        last = g.loc[latest]
        divisions.setdefault(geo, {})[div] = [
            [_pct(e, s) for e, s in zip(g["entries"], g["businesses_start"], strict=True)],
            [_pct(e, s) for e, s in zip(g["exits"], g["businesses_start"], strict=True)],
            [_int(band.get(b)) for b in SIZE_BANDS] if band is not None else None,
            [_int(last.get(m)) for m in ("businesses_start", "entries", "exits", "businesses_end")],
        ]
    ai = json.loads(AUS_INDUSTRY.read_text("utf-8"))
    rows = ai["tables"]["size_division"]["rows"]
    fy = max(r["fy"] for r in rows)
    size_sales: dict[str, dict] = {}
    for r in rows:
        if r["fy"] == fy and r["anzsic"] != "TOT" and r.get("sales") is not None:
            size_sales.setdefault(r["anzsic"], {})[r["size_band"]] = r["sales"]
    for div, v in size_sales.items():
        size_sales[div] = {
            "under20": (v.get("0-4") or 0) + (v.get("5-19") or 0),
            "20-199": v.get("20-199"),
            "200+": v.get("200+"),
            "total": v.get("total"),
        }
    rba = json.loads(RBA.read_text("utf-8"))
    conc = [r for r in rba["tables"]["concentration"]["rows"] if r.get("top4_weighted") is not None]
    top4: dict[str, dict] = {}
    for r in sorted(conc, key=lambda r: r["fyear"]):
        t = top4.setdefault(r["division"], {"years": [], "weighted": [], "median": [], "industries": None})
        t["years"].append(r["fyear"])
        t["weighted"].append(round(100 * r["top4_weighted"], 1))
        t["median"].append(round(100 * r["top4_median"], 1) if r.get("top4_median") is not None else None)
        t["industries"] = r.get("top4_industries")
    return {
        "years": years,
        "cabee": states,
        "cabeeDivision": divisions,
        "sizeBands": list(SIZE_BANDS),
        "sizeSales": size_sales,
        "sizeSalesYear": fy,
        "top4": top4,
        "sources": {
            "cabee": list(SOURCES["cabee"]),
            "australianIndustry": [ai["source"]["title"], ai["source"]["url"]],
            "rba": list(SOURCES["rba_rdp"]),
        },
    }


REGIONAL = ROOT / "data" / "processed" / "abs_regional" / "division_local_year.parquet"


def councils() -> dict:
    """Every council area (LGA 2021) by state, with the SA4 holding most of its residents and that share (DECISIONS
    E-800), from ``data/processed/geo/sa4_lga_2021.csv`` (``pipeline.geo.build_sa4_lga``). The page offers them as a
    second choice after the state. Areas with no residents (unincorporated) are left out."""
    from ..pipeline import geo

    t = geo.sa4_lga()
    t = t[t["persons"] > 0]
    main = t[t["main_sa4"]]
    sa4s = t.groupby("lga_code")["sa4_code"].nunique()
    out: dict[str, list] = {}
    for r in main.sort_values(["state", "lga_name"]).itertuples():
        if r.state not in dict(STATES):
            continue
        out.setdefault(r.state, []).append(
            {
                "code": r.lga_code,
                "name": r.lga_name,
                "sa4": r.sa4_code,
                "sa4Name": r.sa4_name,
                "share": round(100 * r.share_of_lga, 1),
                "sa4s": int(sa4s[r.lga_code]),
            }
        )
    return out


def local_market() -> dict:
    """Businesses and employee jobs by division for each council area, from ABS Data by Region (LGA 2021): businesses
    at 30 June, 2021 to 2025 (CABEE), and employee jobs in each financial year, 2017–18 to 2022–23 (LEED). Only
    divisions and stocks are published at this level: no classes, sizes, entries or exits.

    ``business``: LGA, then division ("" for all industries), then the count each year; ``jobs`` likewise."""
    import pandas as pd

    d = pd.read_parquet(REGIONAL, columns=["measure", "industry_code", "geo_level", "geo_code", "period", "value"])
    d = d[d.geo_level == "LGA"]
    out: dict = {}
    for measure, key in (("businesses", "business"), ("employee_jobs", "jobs")):
        m = d[d.measure == measure]
        years = sorted(m.period.unique())
        wide = m.pivot_table(index=["geo_code", "industry_code"], columns="period", values="value").reindex(
            columns=years
        )
        table: dict[str, dict] = {}
        for (lga, div), row in wide.iterrows():
            table.setdefault(lga, {})[div] = [_int(v) for v in row]
        out[key] = table
        # Businesses: the year of 30 June; jobs: the financial year starting 1 July of that year.
        out[key + "Years"] = [p.year for p in years]
    out["source"] = ["ABS, Data by Region (LGA 2021)", "https://dbr.abs.gov.au/"]
    return out


MLF = ROOT / "data" / "processed" / "abs_mlf" / "sa4_month.parquet"


def council_map() -> dict:
    """Council area boundaries for each state (``pipeline.boundaries.build_councils``), and the frame box around each
    state's capital city: the council areas whose main SA4 is in its Greater Capital City (DECISIONS E-802)."""
    from ..pipeline import geo

    m = json.loads(COUNCIL_MAP.read_text("utf-8"))
    main = geo.sa4_lga()
    main = dict(zip(main[main["main_sa4"]]["lga_code"], main[main["main_sa4"]]["sa4_code"], strict=True))
    out = {}
    for st, layer in m["states"].items():
        city = [a["box"] for a in layer["areas"] if main.get(a["code"]) in CAPITAL_SA4[st]]
        box = [min(b[0] for b in city), min(b[1] for b in city), max(b[2] for b in city), max(b[3] for b in city)]
        out[st] = {"viewBox": layer["viewBox"], "city": box, "areas": [[a["code"], a["path"]] for a in layer["areas"]]}
    return {"states": out, "source": m["source"], "url": m["url"], "licence": m["licence"]}


def regions() -> dict:
    """The wider region of each council area: its SA4 (DECISIONS E-800, step 4, owner's choice of 14 December 2026).

    - ``lf``: from the ABS's modelled Regional Labour Force estimates (MLF1), each SA4's employed persons ('000) and
      unemployment rate (%), averaged over each complete calendar year from 2012, and the latest month. The Labour
      Force regions combine 2021 SA4s 510 and 511 into 508 (``abs_mlf.SA4_TO_REGION``); ``lfRegion`` maps them.
    - ``business`` and ``jobs``: businesses and employee jobs by division in each SA4, the sum of its SA2s in ABS Data
      by Region (SA2s nest in SA4s, so the sums are exact up to the ABS's perturbation of small counts).

    No source publishes employment by industry for SA4s since the ABS stopped table RQ1 (November 2025)."""
    import pandas as pd

    from ..pipeline import abs_mlf

    m = pd.read_parquet(MLF, columns=["measure", "geo_code", "period", "value"])
    w = m.pivot_table(index=["geo_code", "period"], columns="measure", values="value").reset_index()
    w["ur"] = 100 * w["unemployed"] / (w["employed"] + w["unemployed"])
    latest = w["period"].max()
    w["year"] = w["period"].dt.year
    full = w.groupby("year")["period"].transform("nunique") == 12
    ann = w[full].groupby(["geo_code", "year"])[["employed", "ur"]].mean().reset_index()
    years = sorted(ann["year"].unique())
    lf: dict[str, dict] = {}
    for code, g in ann.groupby("geo_code"):
        g = g.set_index("year").reindex(years)
        now = w[(w.geo_code == code) & (w.period == latest)].iloc[0]
        lf[code] = {
            "emp": [None if v != v else round(v, 1) for v in g["employed"]],
            "ur": [None if v != v else round(v, 1) for v in g["ur"]],
            "now": [round(float(now["employed"]), 1), round(float(now["ur"]), 1)],
        }
    d = pd.read_parquet(REGIONAL, columns=["measure", "industry_code", "geo_level", "geo_code", "period", "value"])
    d = d[d.geo_level == "SA2"].assign(sa4=lambda x: x.geo_code.str[:3])
    out: dict = {"lf": lf, "lfYears": [int(y) for y in years], "lfLatest": latest.strftime("%Y-%m")}
    for measure, key in (("businesses", "business"), ("employee_jobs", "jobs")):
        t = d[d.measure == measure].groupby(["sa4", "industry_code", "period"])["value"].sum().unstack("period")
        table: dict[str, dict] = {}
        for (sa4, div), row in t.sort_index(axis=1).iterrows():
            table.setdefault(sa4, {})[div] = [_int(v) for v in row]
        out[key] = table
    out["lfRegion"] = abs_mlf.SA4_TO_REGION
    out["sources"] = {
        "lf": ["ABS, Regional Labour Force, table MLF1 (modelled estimates)", abs_mlf.URL.rsplit("/", 2)[0]],
        "dbr": ["ABS, Data by Region (SA2s summed to SA4)", "https://dbr.abs.gov.au/"],
    }
    return out


def default_requirements_dir() -> Path:
    return default_register_dir() / "requirements"


__all__ = ["PAGE", "payload"]
