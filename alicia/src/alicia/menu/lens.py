"""The Industry lens (beta): a map of Australia, shaded by one of three lenses, over a table of the rules behind it.

The lenses are duplication, restrictiveness and complication (owner's design, 23 December 2026, DECISIONS E-803). This
module gathers the page's data: the rules and each lens's rows (``lens_rows.py``), the departments responsible for them
(``register/responsibility.py``), the maps, and the market figures shown at the bottom of the page once an industry is
chosen. It replaced the page's four tabs, one industry class and one state at a time (DECISIONS E-150 and E-159).

The page is built from the register as it stands, so every requirement or register item added later appears on it
without code changes. The methods note is ``docs/industry_lens.md``.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path
from statistics import median

from ..register import responsibility
from ..register import severity as S
from ..register.requirements import Requirement, load_requirements
from ..register.schema import ChangeRecord
from ..register.source_links import deep_link
from . import lens_rows
from .growth import REPO_MAIN, SOURCES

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


def divisions() -> dict[str, str]:
    return {r["division"]: r["division_name"] for r in json.loads(CLASSES.read_text("utf-8"))["rows"]}


QUOTE_CHARS = lens_rows.QUOTE_CHARS


def cite(s, law_ids: tuple[str, ...], chars: int = QUOTE_CHARS) -> dict:
    """A quoted source for the clause card: what it says, where, and a link to the provision (source_links.py)."""
    link = deep_link(str(s.url), s.locator, s.quote, law_ids)
    quote = " ".join((s.quote or "").split())
    if len(quote) > chars:
        quote = quote[: quote.rfind(" ", 0, chars)] + " …"
    return {"quote": quote, "locator": s.locator, "href": link["href"]}


def subdivisions() -> dict[str, list[str]]:
    """Each ANZSIC subdivision's name and division: the page's subindustries."""
    return {
        r["subdivision"]: [r["subdivision_name"], r["division"]] for r in json.loads(CLASSES.read_text("utf-8"))["rows"]
    }


def law_lists() -> dict[str, dict]:
    """Each government's list of who administers its Acts, with what the page says about the departments on it."""
    out = {}
    for j, s in responsibility.settings()["jurisdictions"].items():
        if "source" in s:
            out[j] = {k: s["source"][k] for k in ("title", "url", "date")}
            out[j]["departments"] = [{k: d[k] for k in ("title", "url")} for d in s.get("department_sources", [])]
            out[j]["notes"] = s.get("department_notes", {})
    return out


def incomplete(counts: dict[str, int]) -> list[str]:
    """The states with fewer than half as many rules in the register as the middle state: not read yet, rather than
    lightly regulated, so the map doesn't shade them."""
    middle = median(counts[c] for c, _ in STATES)
    return [c for c, _ in STATES if counts[c] < middle / 2]


def payload(
    records: list[ChangeRecord], requirements: list[Requirement] | None = None, repo_base: str | None = None
) -> dict:
    reqs = requirements if requirements is not None else load_requirements().requirements
    geo = json.loads(MAP.read_text("utf-8"))
    rows = lens_rows.build(records, reqs, classes(), cite)
    return {
        "page": PAGE[1],
        "states": [{"code": c, "name": n} for c, n in STATES],
        "divisions": divisions(),
        "subdivisions": subdivisions(),
        **rows,
        "incomplete": incomplete(rows["n"]),
        "kinds": S.KIND_LABELS,
        "points": {"kind": S.KIND_POINTS, "when": S.WHEN_POINTS},
        "map": {"viewBox": geo["viewBox"], "areas": geo["areas"]},
        "councilMap": council_map(),
        "councils": councils(),
        "market": market(),
        "localMarket": local_market(),
        "regions": regions(),
        "lists": law_lists(),
        "sources": sources(),
        "repo": repo_base or REPO_MAIN,
        "built": dt.date.today().isoformat(),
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


def sources() -> dict[str, dict]:
    """The datasets and lists behind the page's figures, for its source lines and Excel files."""
    from ..pipeline import abs_mlf

    ai = json.loads(AUS_INDUSTRY.read_text("utf-8"))["source"]
    regional = "https://dbr.abs.gov.au/"
    out = {
        "cabee": SOURCES["cabee"],
        "size": (f"ABS, {ai['title']}", ai["url"]),
        "rba": SOURCES["rba_rdp"],
        "local": ("ABS, Data by Region (council areas, 2021 boundaries)", regional),
        "region": ("ABS, Data by Region (statistical areas level 2, summed to level 4)", regional),
        "labour": ("ABS, Regional Labour Force, table MLF1 (modelled estimates)", abs_mlf.URL.rsplit("/", 2)[0]),
        "boundaries": ("ABS, ASGS Edition 3 (2021), boundaries", json.loads(MAP.read_text("utf-8"))["url"]),
    }
    lists = {
        f"list-{j}": {"label": f"{s['source']['title']}, {s['source']['date']}"}
        | {k: s["source"][k] for k in ("url", "licence")}
        for j, s in responsibility.settings()["jurisdictions"].items()
        if "source" in s
    }
    return {k: {"label": label, "url": url, "licence": "CC BY 4.0"} for k, (label, url) in out.items()} | lists


def market() -> dict:
    """Market structure for the lens, from three authoritative public sources, each at the finest level it is used at:

    - ``cabee``: for Australia and each state, by division and subdivision, entry and exit rates each financial year
      (entries and exits as a share of businesses operating at the start of the year), businesses by employment size
      at the end of the latest year, and the latest year's counts (ABS CABEE). CABEE publishes classes. These are
      their sums, and the rates come from the summed counts. The ABS's own totals can differ slightly, because it
      alters small counts;
    - ``sizeSales``: for each division, Australia, sales and service income by employment size in the latest year
      (ABS Australian Industry, 8155.0, Table 5; finance and insurance is not in the table);
    - ``top4``: for each division, the four largest firms' share of sales in its industries (sales-weighted mean and
      median), 2002 to 2019 (RBA RDP 2025-05, from BLADE).

    Counts of businesses are not market shares; the page labels each figure with its level and year."""
    import pandas as pd

    d = pd.read_parquet(
        CABEE, columns=["measure", "industry_level", "industry_code", "geo_code", "breakdown", "period", "value"]
    )
    d = d[d.industry_level == "class"]
    periods = sorted(d.period.unique())
    latest = periods[-1]
    # Codes that aren't ANZSIC classes (businesses with no industry recorded) match neither, and drop out.
    ids = {r["class"]: (r["division"], r["subdivision"]) for r in json.loads(CLASSES.read_text("utf-8"))["rows"]}
    d = d[d.industry_code.isin(ids)]
    d = pd.concat([d, d.assign(geo_code="AUS")])
    d = pd.concat([d.assign(industry=d.industry_code.map(lambda c, i=i: ids[c][i])) for i in (0, 1)])
    totals = d[d.breakdown == ""].pivot_table(
        index=["geo_code", "industry", "period"], columns="measure", values="value", aggfunc="sum"
    )
    ends = d[(d.breakdown != "") & (d.measure == "businesses_end") & (d.period == latest)]
    sizes = ends.pivot_table(index=["geo_code", "industry"], columns="breakdown", values="value", aggfunc="sum")
    cabee: dict[str, dict] = {}
    for (geo, code), g in totals.groupby(level=[0, 1]):
        g = g.droplevel([0, 1]).reindex(periods)
        band = sizes.loc[(geo, code)] if (geo, code) in sizes.index else None
        last = g.loc[latest]
        cabee.setdefault(geo, {})[code] = [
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
        "years": [p.year for p in periods],
        "cabee": cabee,
        "sizeSales": size_sales,
        "sizeSalesYear": fy,
        "top4": top4,
    }


REGIONAL = ROOT / "data" / "processed" / "abs_regional" / "division_local_year.parquet"


def councils() -> dict:
    """Every council area (LGA 2021) by state, with the SA4 holding most of its residents and the number of SA4s it
    spans (DECISIONS E-800), from ``data/processed/geo/sa4_lga_2021.csv`` (``pipeline.geo.build_sa4_lga``). The page
    offers them once a state is chosen. Areas with no residents (unincorporated) are left out."""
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
                "sa4s": int(sa4s[r.lga_code]),
            }
        )
    return out


def local_market() -> dict:
    """Businesses and employee jobs by division for each council area, from ABS Data by Region (LGA 2021). Only
    divisions and stocks are published at this level: no classes, sizes, entries or exits.

    ``business``: council area, then division ("" for all industries), then the count at 30 June of each year in
    ``businessYears`` (CABEE). ``jobs``: the same, with one count, for the financial year that starts in ``jobsYear``
    (LEED)."""
    import pandas as pd

    d = pd.read_parquet(REGIONAL, columns=["measure", "industry_code", "geo_level", "geo_code", "period", "value"])
    d = d[d.geo_level == "LGA"]
    stocks = d[d.measure == "businesses"].pivot_table(
        index=["geo_code", "industry_code"], columns="period", values="value"
    )
    business: dict[str, dict] = {}
    for (lga, div), row in stocks.sort_index(axis=1).iterrows():
        business.setdefault(lga, {})[div] = [_int(v) for v in row]
    jobs = d[d.measure == "employee_jobs"]
    latest = jobs.period.max()
    return {
        "business": business,
        "businessYears": [p.year for p in sorted(stocks.columns)],
        "jobs": _by_place(jobs[jobs.period == latest].set_index(["geo_code", "industry_code"])["value"]),
        "jobsYear": latest.year,
    }


def _by_place(values) -> dict[str, dict]:
    """A series indexed by place and industry, as one table for each place, without its gaps."""
    out: dict[str, dict] = {}
    for (place, industry), v in values.dropna().items():
        out.setdefault(place, {})[industry] = int(v)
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
    return out


def regions() -> dict:
    """The wider region of each council area: its SA4 (DECISIONS E-800, step 4, owner's choice of 14 December 2026).

    - ``unemployment``: from the ABS's modelled Regional Labour Force estimates (MLF1), each SA4's unemployment rate
      (%), averaged over each complete calendar year from 2012 (``rate``), and in the latest month (``now``). The
      Labour Force regions combine 2021 SA4s 510 and 511 into 508 (``abs_mlf.SA4_TO_REGION``); ``combined`` maps them.
    - ``business`` and ``jobs``: the latest businesses and employee jobs by division in each SA4, the sum of its SA2s
      in ABS Data by Region (SA2s nest in SA4s, so the sums are exact up to the ABS's perturbation of small counts).

    No source publishes employment by industry for SA4s since the ABS stopped table RQ1 (November 2025)."""
    import pandas as pd

    from ..pipeline import abs_mlf

    m = pd.read_parquet(MLF, columns=["measure", "geo_code", "period", "value"])
    w = m.pivot_table(index=["geo_code", "period"], columns="measure", values="value").reset_index()
    w["ur"] = 100 * w["unemployed"] / (w["employed"] + w["unemployed"])
    latest = w["period"].max()
    w["year"] = w["period"].dt.year
    full = w.groupby("year")["period"].transform("nunique") == 12
    ann = w[full].groupby(["geo_code", "year"])[["ur"]].mean().reset_index()
    years = sorted(ann["year"].unique())
    unemployment: dict[str, dict] = {}
    for code, g in ann.groupby("geo_code"):
        g = g.set_index("year").reindex(years)
        now = w[(w.geo_code == code) & (w.period == latest)].iloc[0]
        unemployment[code] = {
            "rate": [None if v != v else round(v, 1) for v in g["ur"]],
            "now": round(float(now["ur"]), 1),
        }
    d = pd.read_parquet(REGIONAL, columns=["measure", "industry_code", "geo_level", "geo_code", "period", "value"])
    d = d[d.geo_level == "SA2"].assign(sa4=lambda x: x.geo_code.str[:3])
    out: dict = {}
    for measure, key in (("businesses", "business"), ("employee_jobs", "jobs")):
        m = d[d.measure == measure]
        out[key] = _by_place(m[m.period == m.period.max()].groupby(["sa4", "industry_code"])["value"].sum())
    return out | {
        "unemployment": unemployment,
        "years": [int(y) for y in years],
        "latest": latest.strftime("%Y-%m"),
        "combined": abs_mlf.SA4_TO_REGION,
    }


__all__ = ["PAGE", "payload"]
