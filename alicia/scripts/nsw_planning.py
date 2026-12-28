"""What each NSW zone allows, and the NSW planning rules that limit competition (planning pilot, E-900 and E-901).

Reads every local environmental plan (LEP) in the corpus that the NSW land zoning map still uses, and writes to
data/processed/legislation/:
- nsw_planning_zones.csv: one row per plan and zone, with the zone's default for uses it does not name;
- nsw_zone_uses.csv.gz: for each plan, zone and land use, whether the use is allowed without consent, needs
  consent or is prohibited, and which words of the Land Use Table decide it;
- nsw_zone_use_summary.csv: the same, counted across plans for each zone and use;
- nsw_planning_size_limits.csv: the size limits each plan sets under standard clause 5.4;
- nsw_planning_restrictions.csv: clauses and zone objectives that limit competition, each quoted.

How a use is decided. Under clause 2.3(3)(b) of every plan, a type of use named separately in a zone's table is not
covered by a broader type named in the same table. So the narrowest named term wins: the use itself, then the type it
belongs to, then the next type up. The types come from the dictionary's own notes ("Shops are a type of retail
premises"). If none is named, the zone's catch-all applies ("Any other development not specified in item 2 or 3").

Limits. The corpus copies date from 2023 to March 2025, and the NSW register refuses automated requests, so later
amendments are not read. Additional permitted uses (Schedule 1), local clauses and state policies can change the
answer for a site. State precinct plans (such as the Western Sydney growth centres) are not read.

Run from alicia/, after scripts/fetch_oalc.py: uv run python scripts/nsw_planning.py [--refresh-map]
"""

from __future__ import annotations

import csv
import datetime as dt
import gzip
import io
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/processed/legislation"
CORPUS = ROOT / "data/raw/oalc/new_south_wales.jsonl.gz"
MAP_LIST = OUT / "nsw_zoning_map_index.csv"
LGAS = ROOT / "data/processed/geo/sa4_lga_2021.csv"
MAP_URL = (
    "https://mapprod3.environment.nsw.gov.au/arcgis/rest/services/Planning/"
    "EPI_Primary_Planning_Layers/MapServer/2/query"
)
QUOTE_LIMIT = 300
SECTIONS = {
    "Permitted without consent": "without consent",
    "Permitted with consent": "with consent",
    "Prohibited": "prohibited",
}
# Zone codes on the map that mark land no zone applies to, not a zone.
NOT_ZONES = {"DM", "UL"}


def flat(text: str) -> str:
    return " ".join(text.replace("’", "'").replace("‘", "'").split())


# ---------------------------------------------------------------- sources


def refresh_map() -> None:
    """The plans and zones on the NSW land zoning map, with the date each was last updated."""
    stats = [
        {"statisticType": "max", "onStatisticField": "CURRENCY_DATE", "outStatisticFieldName": "cur"},
        {"statisticType": "count", "onStatisticField": "OBJECTID", "outStatisticFieldName": "n"},
    ]
    rows: list[dict] = []
    while True:
        params = {
            "where": "EPI_TYPE='LEP'",
            "groupByFieldsForStatistics": "EPI_NAME,LGA_NAME,SYM_CODE,LAY_CLASS",
            "outStatistics": json.dumps(stats),
            "orderByFields": "EPI_NAME,LGA_NAME,SYM_CODE,LAY_CLASS",
            "resultOffset": len(rows),
            "resultRecordCount": 5000,
            "returnGeometry": "false",
            "f": "json",
        }
        reply = httpx.get(MAP_URL, params=params, timeout=120).raise_for_status().json()
        if "error" in reply:
            raise SystemExit(reply["error"])
        page = [f["attributes"] for f in reply["features"]]
        rows += page
        if not page or not reply.get("exceededTransferLimit"):
            break
    with MAP_LIST.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["plan", "council", "zone", "zone_name", "areas", "map_current_to", "read_on"])
        for r in rows:
            day = dt.datetime.fromtimestamp(r["cur"] / 1000, dt.UTC).date().isoformat() if r["cur"] else ""
            w.writerow(
                [r["EPI_NAME"], r["LGA_NAME"], r["SYM_CODE"], r["LAY_CLASS"], r["n"], day, dt.date.today().isoformat()]
            )


def plans() -> dict[str, dict]:
    out = {}
    with gzip.open(CORPUS, "rt", encoding="utf-8") as fh:
        for line in fh:
            if "Local Environmental Plan" not in line[:1500]:
                continue
            d = json.loads(line)
            name = re.sub(r"( \(\d{4}-\d+\))? \(NSW\)$", "", d["citation"])
            if "Local Environmental Plan" in name:
                out[name] = d
    return out


# ---------------------------------------------------------------- the Land Use Table


def land_use_table(text: str) -> dict[tuple[str, str], dict[str, list[str]]]:
    lines = text.split("\n")
    zones: dict[tuple[str, str], dict[str, list[str]]] = {}
    zone, section = None, None
    for i, line in enumerate(lines):
        s = line.strip()
        m = re.match(r"^Zone ([A-Z]{1,3}\d{0,2})\s+(\S.*)$", s)
        if m and any(re.match(r"\s*1\s+Objectives", x) for x in lines[i + 1 : i + 4]):
            zone, section = (m[1], flat(m[2])), None
            zones[zone] = {}
            continue
        if zone is None or not s:
            continue
        m = re.match(r"^[1-5]\s+(Objectives of zone|Permitted without consent|Permitted with consent|Prohibited)$", s)
        if m:
            section = m[1]
            zones[zone][section] = []
        elif re.match(r"^(Part|Schedule) \d", s):
            zone = None
        elif section:
            zones[zone][section].append(flat(s))
    return zones


IRREGULAR = {
    "premises": "premises",
    "works": "works",
    "supplies": "supplies",
    "rooms": "rooms",
    "units": "units",
    "accommodation": "accommodation",
}


def singular(term: str) -> str:
    """The dictionary's form of a term in the table ("Restaurants or cafes" -> "restaurant or cafe")."""

    def one(word: str) -> str:
        if word in IRREGULAR or word == "charter":
            return word
        if word.endswith("ies"):
            return word[:-3] + "y"
        if word.endswith(("ches", "shes", "sses")):
            return word[:-2]
        return word[:-1] if word.endswith("s") and not word.endswith("ss") else word

    t = term.lower()
    if t in KEEP_PLURAL:
        return t
    t = re.sub(r"[a-z'-]+", lambda m: one(m[0]) if m[0] not in {"sales", "services", "goods"} else m[0], t)
    return ALIASES.get(t, t)


KEEP_PLURAL = {
    "environmental protection works",
    "port facilities",
    "wharf or boating facilities",
    "sawmill or log processing works",
    "health consulting rooms",
    "electricity generating works",
    "self-storage units",
}
ALIASES = {
    "crematoria": "crematorium",
    "flood mitigation works": "flood mitigation work",
    "correctional facility": "correctional centre",
    "air strip": "airstrip",
    "environmental protection facility": "environmental facility",
    "environment protection works": "environmental protection works",
    "boating launching ramp": "boat launching ramp",
    "sewerage reticulation system": "sewage reticulation system",
    "sewerage treatment plant": "sewage treatment plant",
    "sewage treatment system": "sewage treatment plant",
    "group home (transitional)": "transitional group home",
    "group home (permanent)": "permanent group home",
    "dairy (pasture- based)": "dairy (pasture-based)",
    "electricity generation works": "electricity generating works",
    "rural workers' dwelling": "rural worker's dwelling",
    "rural worker's dwelling": "rural worker's dwelling",
    "backpackers' accommodation": "backpackers' accommodation",
    "home business": "home business",
    "home busines": "home business",
    "early education and childcare facility": "early education and care facility",
    "early education and child care facility": "early education and care facility",
    "home-based childcare": "home-based child care",
    "centre based child care facility": "centre-based child care facility",
    "sex service premises": "sex services premises",
    "highway services centre": "highway service centre",
    "charter or tourism boating facility": "charter and tourism boating facility",
    "charter tourism and boating facility": "charter and tourism boating facility",
    "charter boating and tourism facility": "charter and tourism boating facility",
    "charter and tourism facility": "charter and tourism boating facility",
    "vehicle sale or hire premises": "vehicle sales or hire premises",
    "warehouse distribution centre": "warehouse or distribution centre",
    "warehouse and distribution centre": "warehouse or distribution centre",
    "warehouse or distribution premises": "warehouse or distribution centre",
    "landscape material supplies": "landscaping material supplies",
    "recreational facility (major)": "recreation facility (major)",
    "recreational facility (outdoor)": "recreation facility (outdoor)",
    "recreations area": "recreation area",
    "respite day care facility": "respite day care centre",
    "animal boarding or training facility": "animal boarding or training establishment",
    "animal boarding and training establishment": "animal boarding or training establishment",
    "education establishment": "educational establishment",
    "home-based child care centre": "home-based child care",
    "resources recovery facility": "resource recovery facility",
    "hotel and motel accommodation": "hotel or motel accommodation",
    "transport deport": "transport depot",
    "take-away food and drink premises": "take away food and drink premises",
    "heavy industrial storage facility": "heavy industrial storage establishment",
    "information and educational facility": "information and education facility",
    "artisan food and drink premises": "artisan food and drink industry",
    "vehicle repairs station": "vehicle repair station",
    "vehicles sales or hire premises": "vehicle sales or hire premises",
    "water or resource transfer station": "waste or resource transfer station",
    "sawmill or log processing industry": "sawmill or log processing works",
    "port facility": "port facilities",
    "wharf or boating facility": "wharf or boating facilities",
    "shop-top housing": "shop top housing",
    "multi-dwelling housing": "multi dwelling housing",
}


def dictionary_parents(text: str) -> dict[str, str]:
    """Each term's broader type, from the dictionary's notes."""
    d = text[text.rfind("Dictionary\n") :]
    out = {}
    for m in re.finditer(
        r"\n\s*(?:Note—\s*)?([A-Z][^\n.;]{2,90}?) (?:is a type|are a type|are types|is a form|are a form) of "
        r"([^\n.]{3,80}?)\s*[—–-]\s*see",
        d,
    ):
        out[singular(flat(m[1]))] = singular(flat(m[2]))
    return out


def split_terms(items: list[str], known: set[str]) -> tuple[list[str], bool, list[str]]:
    """The terms named in one item of the table, whether it holds the catch-all, and anything not recognised."""
    terms, rest, other = [], False, []
    for raw in re.split(r"[;:]", " ".join(items)):
        t = raw.strip().rstrip(".").strip()
        if not t or t == "Nil":
            continue
        if re.match(r"Any (other )?development not (specified|listed)", t):
            rest = True
            continue
        s = singular(t)
        if s in known:
            terms.append(s)
            continue
        # A missing semicolon joins two terms ("Aquaculture Roads", "Depots, function centres").
        parts = [p for p in re.split(r",\s*| (?=[A-Z])", t) if p]
        if len(parts) > 1 and all(singular(p) in known for p in parts):
            terms += [singular(p) for p in parts]
        else:
            other.append(t)
    return terms, rest, other


# ---------------------------------------------------------------- clauses


def clauses(text: str) -> dict[str, tuple[str, str]]:
    """{number: (heading, text)} for the body of the plan, before the schedules."""
    starts = [m.start() for m in re.finditer(r"(?m)^\s*1\.1\s+Name of", text)]
    body = text[starts[-1] : text.rfind("Dictionary\n")]
    s = re.search(r"(?m)^\s*Schedule 1\s+Additional", body)
    body = body[: s.start()] if s else body
    ms = list(re.finditer(r"(?m)^\s*(?:\d+\.\d+\s+(?=\d+\.\d))?(\d{1,2}\.\d{1,3}[A-Z]{0,3})\s+(\S[^\n]*)$", body))
    out = {}
    for j, m in enumerate(ms):
        end = ms[j + 1].start() if j + 1 < len(ms) else len(body)
        whole = re.split(r"\n\s*(?:Part|Division) \d+[A-Z]?\s", body[m.start() : end])[0]
        out[m[1]] = (flat(m[2]), flat(whole))
    return out


def subclause(text: str, n: str) -> str:
    """Subclause (n) of a clause, or the words after its heading when it has none."""
    m = re.search(
        rf"(?:^|\s)(\({re.escape(n)}\) (?=[A-Z]).*?)(?=\s\(\d+[A-Z]*\) (?:[A-Z]|\(Repealed)|\sNote[.—]|$)", text
    )
    if not m:
        raise SystemExit(f"no subclause ({n}) in {text[:90]}")
    return m[1].strip()


def clip(quote: str) -> str:
    """At most QUOTE_LIMIT characters, cut at a word and never altered (the licensing approach, 2 December 2026)."""
    if len(quote) <= QUOTE_LIMIT:
        return quote
    return quote[: quote.rfind(" ", 0, QUOTE_LIMIT + 1)].rstrip()


CAPS = {
    "home business": (r"purposes of a home business [^.]*?more than ([\d,]+) square metres", "m2"),
    "kiosk": (r"purposes of a kiosk [^.]*?not exceed ([\d,]+) square metres", "m2"),
    "neighbourhood shop": (r"purposes of a neighbourhood shop [^.]*?not exceed ([\d,]+) square metres", "m2"),
    "neighbourhood supermarket": (
        r"purposes of a neighbourhood supermarket [^.]*?not exceed ([\d,]+) ?(?:square metres|m2)",
        "m2",
    ),
    "roadside stall": (r"purposes of a roadside stall [^.]*?not exceed ([\d,]+) square metres", "m2"),
    "bed and breakfast accommodation": (r"purposes of bed and breakfast [^.]*?no more than (\d+) bedrooms", "bedrooms"),
    "farm stay accommodation": (r"purposes of farm stay [^.]*?no more than (\d+) bedrooms", "bedrooms"),
    "industrial retail outlet": (
        r"purposes of an industrial retail outlet [^.]*?not exceed— \(a\) (\d+)% [^.]*?\(b\) ([\d,]+) square metres",
        "% of floor area, or m2 if less",
    ),
    "artisan food and drink industry": (
        r"purposes of an artisan food and drink industry [^.]*?not exceed— \(a\) (\d+)% [^.]*?\(b\) ([\d,]+) square",
        "% of floor area, or m2 if less",
    ),
}

# Clauses that limit competition, chosen by reading every local clause a keyword screen returned (582 clauses).
# (plan, clause, subclause quoted, type, uses, limit)
CAP, TOTAL, SMALL, NUM, IMPACT, HIER, USE = (
    "size cap per business",
    "size cap for an area or site",
    "minimum size",
    "limit on number",
    "economic impact test",
    "centre hierarchy test",
    "limit on kind of business",
)
RULES = [
    ("Albury 2010", "7.14", "3", CAP, "business premises; office premises; specialised retail premises", "250 m2"),
    ("Albury 2010", "7.14", "4", IMPACT, "business premises; office premises; specialised retail premises", ""),
    ("Albury 2010", "7.15", "2", CAP, "business premises; office premises; specialised retail premises", "250 m2"),
    ("Armidale Regional 2012", "6.9", "2", CAP, "shop; specialised retail premises", "1,500 m2"),
    ("Armidale Regional 2012", "6.10", "2", CAP, "shop; specialised retail premises", "100 m2"),
    ("Bathurst Regional 2014", "7.15", "3", CAP, "landscaping material supplies; local distribution premises; rural supplies; specialised retail premises; timber yard; vehicle sales or hire premises", "400 m2"),  # noqa: E501
    ("Bathurst Regional 2014", "7.15", "4", IMPACT, "landscaping material supplies; local distribution premises; rural supplies; specialised retail premises; timber yard; vehicle sales or hire premises", ""),  # noqa: E501
    ("Bega Valley 2013", "6.10", "2", TOTAL, "commercial premises; community facility; retail premises", "5,000 m2"),
    ("Blacktown 2015", "7.11", "2", NUM, "market", "500 stalls of up to 10 m2 each"),
    ("Blue Mountains 2015", "6.26", "3", CAP, "shop; specialised retail premises", "1,500 m2"),
    ("Bourke 2012", "6.6", "3", CAP, "business premises; office premises", "250 m2"),
    ("Campbelltown 2015", "7.22", "3", CAP, "retail premises", "100 m2"),
    ("Campbelltown 2015", "7.23", "3", CAP, "garden centre; hardware and building supplies; landscaping material supplies; rural supplies; take away food and drink premises", "500 m2"),  # noqa: E501
    ("Campbelltown 2015", "7.29", "2", TOTAL, "retail premises", "23,000 m2"),
    ("Campbelltown 2015", "7.30", "2", CAP, "pub; small bar", "80 m2"),
    ("Central Coast 2022", "7.14", "3", TOTAL, "office premises", "30% of the land"),
    ("Central Coast 2022", "7.15", "3", TOTAL, "office premises", "30% of the land"),
    ("Central Coast 2022", "7.15", "4", CAP, "specialised retail premises", "1,000 m2"),
    ("Central Coast 2022", "7.16", "4", CAP, "specialised retail premises", "2,000 m2"),
    ("Cessnock 2011", "7.11B", "2", CAP, "food and drink premises", "150 m2"),
    ("Coffs Harbour 2013", "7.13", "2", HIER, "all development", ""),
    ("Coffs Harbour 2013", "7.14", "2", CAP, "business premises; office premises; retail premises", "750 m2"),
    ("Coffs Harbour 2013", "7.14", "3", TOTAL, "business premises; office premises", "600 m2 per lot"),
    ("Cumberland 2021", "6.21", "3", TOTAL, "retail premises", "2,500 m2"),
    ("Dubbo Regional 2022", "7.11", "2", CAP, "business premises; office premises; retail premises; light industry", "200 m2 (business and office); 150 m2 (retail and light industry)"),  # noqa: E501
    ("Dubbo Regional 2022", "7.12", "3", CAP, "retail premises", "1,000 m2"),
    ("Dubbo Regional 2022", "7.12", "4", IMPACT, "shop", "500 m2 or more"),
    ("Dubbo Regional 2022", "7.13", "2", SMALL, "commercial premises", "more than 1,000 m2 and less than 5,000 m2"),
    ("Dubbo Regional 2022", "7.13", "3", NUM, "pub; recreation facility (indoor)", "1 of each"),
    ("Dubbo Regional 2022", "7.13", "4", IMPACT, "commercial premises", ""),
    ("Dubbo Regional 2022", "7.20", "", CAP, "specialised retail premises", "500 m2"),
    ("Dubbo Regional 2022", "7.21", "", CAP, "pub; registered club; recreation facility (indoor)", "500 m2"),
    ("Georges River 2021", "6.14", "", CAP, "restaurant or cafe; take away food and drink premises", "20% of the industrial floor area, or 200 m2"),  # noqa: E501
    ("Goulburn Mulwaree 2009", "7.6", "", CAP, "shop", "450 m2 (Zone MU1); 150 m2 (Zone E3)"),
    ("Great Lakes 2014", "7.16", "2", NUM, "neighbourhood shop", "1 per lot"),
    ("Inner West 2022", "6.18", "2", TOTAL, "restaurant or cafe; take away food and drink premises", "50 m2"),
    ("Inner West 2022", "6.21", "3", USE, "business premises; office premises", "creative purposes only"),
    ("Ku-ring-gai 2015", "6.9", "2", CAP, "commercial premises", "1,000 m2"),
    ("Ku-ring-gai 2015", "6.9", "3", IMPACT, "commercial premises", "500 m2 or more"),
    ("Lake Macquarie 2014", "7.9", "3", CAP, "service station", "shop area up to 50% of the building"),
    ("Lake Macquarie 2014", "7.24", "2", SMALL, "retail premises", "at least 13,000 m2, run by one operator"),
    ("Liverpool 2008", "7.22", "5", TOTAL, "retail premises", "8,000 m2 per building"),
    ("Liverpool 2008", "7.23", "1", CAP, "specialised retail premises", "2,500 m2"),
    ("Liverpool 2008", "7.23", "2", CAP, "retail premises", "1,600 m2"),
    ("Liverpool 2008", "7.25", "2", CAP, "food and drink premises; shop", "300 m2 (food and drink); 1,500 m2 (shop)"),
    ("Liverpool 2008", "7.26", "1", CAP, "restaurant or cafe; take away food and drink premises", "200 m2"),
    ("Liverpool 2008", "7.30", "", TOTAL, "retail premises", "35% of floor area"),
    ("Liverpool 2008", "7.32", "", TOTAL, "retail premises", "1,000 m2"),
    ("Liverpool 2008", "7.41", "3", CAP, "warehouse or distribution centre", "2,000 m2"),
    ("Manly 2013", "6.16", "4", CAP, "retail premises", "1,000 m2"),
    ("Mid-Western Regional 2012", "6.13", "2", CAP, "retail premises", "1,280 m2"),
    ("Mid-Western Regional 2012", "6.13", "3", IMPACT, "retail premises", ""),
    ("Orange 2011", "7.13", "2", CAP, "landscaping material supplies; local distribution premises; rural supplies; specialised retail premises; timber yard", "400 m2"),  # noqa: E501
    ("Parramatta 2023", "6.25", "2", TOTAL, "commercial premises", "2,000 m2"),
    ("Penrith 2010", "7.12", "2", TOTAL, "commercial premises", "500 m2 to 10,000 m2, by site"),
    ("Penrith 2010", "7.25", "3", USE, "warehouse or distribution centre", "only with a health, cultural or technology industry"),  # noqa: E501
    ("Penrith 2010", "9.3", "1", TOTAL, "retail premises", "12,500 m2"),
    ("Penrith 2010", "9.5", "", TOTAL, "office premises", "25,000 m2"),
    ("Port Macquarie-Hastings 2011", "7.11", "2", CAP, "commercial premises", "2,000 m2"),
    ("Port Macquarie-Hastings 2011", "7.12", "2", CAP, "hardware and building supplies; shop; specialised retail premises", "250 m2"),  # noqa: E501
    ("Port Macquarie-Hastings 2011", "7.19", "2", CAP, "business premises; office premises", "300 m2"),
    ("Port Stephens 2013", "7.14", "2", CAP, "retail premises", "750 m2"),
    ("Port Stephens 2013", "7.16", "2", TOTAL, "business premises; retail premises", "600 m2"),
    ("Port Stephens 2013", "7.20", "3", CAP, "commercial premises", "500 m2 each; 2,100 m2 in all"),
    ("Port Stephens 2013", "7.24", "3", TOTAL, "commercial premises; neighbourhood supermarket", "5,500 m2"),
    ("Snowy River 2013", "7.10", "2", CAP, "shop", "2,500 m2"),
    ("Sydney 2012", "7.23", "3", CAP, "market; shop", "1,000 m2"),
    ("Sydney 2012", "7.23A", "3", USE, "retail premises", "no shopping centres"),
    ("Sydney 2012", "7.32", "3", CAP, "specialised retail premises; vehicle sales or hire premises", "1,000 m2"),
    ("Tamworth Regional 2010", "7.4", "2", CAP, "business premises; cellar door premises; food and drink premises; market; office premises; shop", "2,500 m2"),  # noqa: E501
    ("The Hills 2019", "7.12", "2", TOTAL, "commercial premises", "6,900 m2"),
    ("Wagga Wagga 2010", "7.9", "2", HIER, "all development", ""),
    ("Wagga Wagga 2010", "7.10", "2", SMALL, "business premises", "at least 1,000 m2"),
    ("Waverley 2012", "6.8", "3", CAP, "retail premises", "500 m2"),
    ("Willoughby 2012", "6.22", "2", SMALL, "business premises; office premises", "at least 1,200 m2, and no harm to 2 centres"),  # noqa: E501
    ("Wollongong 2009", "8.7", "2", CAP, "shop", "400 m2"),
]  # fmt: skip
SEPARATION = re.compile(r"^(Location of )?(restricted premises|sex services premises)", re.I)
CENTRES = re.compile(
    r"hierarchy|primacy|trading performance|economic strength of Green Square|economic strength of the City|"
    r"(protect|maintain)[^.;]*viability[^.;]*centre|economy of the|core commercial functions|"
    r"principal retail area|centres remain the focus|located within the|are located in the|"
    r"(viability|status) of [^.;]*(centre|business district)",
    re.I,
)
RIVAL = re.compile(
    r"compete with|limiting|limit the|hierarch|primacy|detract from|advers|prejudice|erod|undermin|compromis|impact",
    re.I,
)
CENTRE_WORD = re.compile(r"centre|business district|retail|main street|shopping", re.I)
NOT_CENTRE = re.compile(
    r"residential amenity|traffic|infrastructure|ground floor|waterway|amenity of|living environment|"
    r"employment generating|settlement hierarchy|primary objective of the zone|city living|sense of place|"
    r"uses within the zone",
    re.I,
)


def short(name: str) -> str:
    return name.replace(" Local Environmental Plan", "")


# ---------------------------------------------------------------- build


# Uses a business would run that E-3 did not match to an industry class.
EXTRA_USES = [
    "neighbourhood shop",
    "market",
    "kiosk",
    "roadside stall",
    "rural supplies",
    "industrial retail outlet",
    "storage premises",
    "self-storage units",
    "local distribution premises",
    "small bar",
    "cellar door premises",
    "home business",
    "home industry",
    "commercial premises",
    "boarding house",
    "backpackers' accommodation",
    "serviced apartment",
    "bed and breakfast accommodation",
    "farm stay accommodation",
    "camping ground",
    "eco-tourist facility",
    "marina",
    "highway service centre",
    "restricted premises",
    "respite day care centre",
    "mortuary",
    "agritourism",
    "agricultural produce industry",
    "stock and sale yard",
    "health services facility",
    "industrial training facility",
]


def write(name: str, rows: list[dict]) -> None:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    data = buf.getvalue().encode("utf-8")
    if name.endswith(".gz"):
        data = gzip.compress(data, mtime=0)
    (OUT / name).write_bytes(data)
    print(f"{name}: {len(rows):,} rows")


def lga_codes() -> dict[str, tuple[str, str]]:
    def norm(s: str) -> str:
        s = re.sub(r"\(.*?\)|council|city of|city|shire|municipality of|the ", " ", s.lower())
        return re.sub(r"[^a-z]", "", s)

    with LGAS.open(encoding="utf-8") as fh:
        table = {norm(r["lga_name"]): (r["lga_code"], r["lga_name"]) for r in csv.DictReader(fh) if r["state"] == "NSW"}
    return table | {"__norm__": norm}  # type: ignore[dict-item]


def main() -> None:
    if "--refresh-map" in sys.argv or not MAP_LIST.exists():
        refresh_map()
    with MAP_LIST.open(encoding="utf-8") as fh:
        index = list(csv.DictReader(fh))
    on_map: dict[str, set[str]] = defaultdict(set)
    councils: dict[str, set[str]] = defaultdict(set)
    current: dict[str, str] = {}
    for r in index:
        if "Local Environmental Plan" not in r["plan"]:
            continue
        on_map[r["plan"]].add(r["zone"])
        councils[r["plan"]].add(r["council"])
        current[r["plan"]] = max(current.get(r["plan"], ""), r["map_current_to"])
    codes = lga_codes()
    norm = codes.pop("__norm__")  # type: ignore[arg-type]
    unmatched = {c for cs in councils.values() for c in cs if c and norm(c) not in codes}
    print("council names with no ABS code:", sorted(unmatched))

    laws = plans()
    read = {n: laws[n] for n in sorted(on_map) if n in laws and land_use_table(laws[n]["text"])}
    print(f"{len(on_map)} plans on the map, {len(read)} read; not read: {sorted(set(on_map) - set(read))}")

    with (OUT / "land_use_definitions.csv").open(encoding="utf-8") as fh:
        defined = {singular(r["term"]) for r in csv.DictReader(fh) if r["state"] == "NSW"}
    with (OUT / "land_use_terms.csv").open(encoding="utf-8") as fh:
        matched = {singular(r["term"]) for r in csv.DictReader(fh) if r["state"] == "NSW" and r["term"]}
    votes: dict[str, Counter] = defaultdict(Counter)
    for d in read.values():
        for child, parent in dictionary_parents(d["text"]).items():
            votes[child][parent] += 1
    # The dictionary is standard across plans; the few differences are older wording, so the common one is used.
    parent = {c: v.most_common(1)[0][0] for c, v in votes.items() if v.most_common(1)[0][1] > len(read) / 2}
    parent["local distribution premises"] = "warehouse or distribution centre"
    known = (
        defined
        | set(parent)
        | set(parent.values())
        | {"road", "home occupation (sex services)", "advertising structure", "feedlot"}
    )
    # Uses reported: those matched to an industry class in E-3, and further uses a business would run.
    uses = sorted((matched & known) | set(EXTRA_USES))
    missing = [u for u in uses if u not in known]
    if missing:
        raise SystemExit(f"uses not in the dictionary: {missing}")

    zone_rows, use_rows, unknown = [], [], Counter()
    tally: dict[tuple[str, str], Counter] = defaultdict(Counter)
    zone_names: dict[str, Counter] = defaultdict(Counter)
    for plan, d in read.items():
        table = land_use_table(d["text"])
        text_zones = {z for z, _ in table}
        for (zone, zname), sections in table.items():
            named: dict[str, str] = {}
            default = ""
            clash = set()
            for section, status in SECTIONS.items():
                terms, rest, other = split_terms(sections.get(section, []), known)
                unknown.update(other)
                for t in terms:
                    if t in named and named[t] != status:
                        clash.add(t)
                    named.setdefault(t, status)
                if rest:
                    default = status
            counts = Counter()
            for use in uses:
                t, status, why = use, "", ""
                while t:
                    if t in clash:
                        status, why = "unclear", f"{t} is named in 2 items"
                        break
                    if t in named:
                        status, why = named[t], "named" if t == use else f"as a type of {t}"
                        break
                    t = parent.get(t, "")
                if not status:
                    status, why = (default, "catch-all") if default else ("not stated", "no catch-all")
                counts[status] += 1
                use_rows.append({"plan": short(plan), "zone": zone, "use": use, "status": status, "decided_by": why})
                tally[(zone, use)][status] += 1
            zone_names[zone][zname] += 1
            lgas = sorted({codes[norm(c)][0] for c in councils[plan] if norm(c) in codes})
            zone_rows.append(
                {
                    "plan": short(plan),
                    "lga_codes": ";".join(lgas),
                    "zone": zone,
                    "zone_name": zname,
                    "uses_not_named": default or "not stated",
                    "uses_without_consent": counts["without consent"],
                    "uses_with_consent": counts["with consent"],
                    "uses_prohibited": counts["prohibited"],
                    "mapped_purpose_allowed": any(
                        "purpose shown on the Land Zoning Map" in " ".join(v) for v in sections.values()
                    ),
                    "zone_on_map": zone in on_map[plan],
                    "text_as_at": d["date"],
                    "map_current_to": current[plan],
                    "map_zones_not_in_text": ";".join(sorted(on_map[plan] - text_zones - NOT_ZONES)),
                    "url": d["url"],
                    "corpus_version_id": d["version_id"],
                }
            )
            if clash:
                print("named in 2 items:", short(plan), zone, sorted(clash))
    print("table entries not recognised:", unknown.most_common(40))
    write("nsw_planning_zones.csv", zone_rows)
    write("nsw_zone_uses.csv.gz", use_rows)
    write(
        "nsw_zone_use_summary.csv",
        [
            {
                "zone": z,
                "zone_name": zone_names[z].most_common(1)[0][0],
                "use": u,
                "plans_with_zone": sum(c.values()),
                "without_consent": c["without consent"],
                "with_consent": c["with consent"],
                "prohibited": c["prohibited"],
                "unclear_or_not_stated": c["unclear"] + c["not stated"],
                "share_prohibited": round(c["prohibited"] / sum(c.values()), 3),
            }
            for (z, u), c in sorted(tally.items())
        ],
    )

    cap_rows, rule_rows = [], []

    def rule(plan: str, d: dict, locator: str, kind: str, used: str, limit: str, aim: str, quote: str) -> None:
        rule_rows.append(
            {
                "plan": short(plan),
                "lga_codes": ";".join(sorted({codes[norm(c)][0] for c in councils[plan] if norm(c) in codes})),
                "locator": locator,
                "type": kind,
                "uses": used,
                "limit": limit,
                "stated_aim": aim,
                "quote": clip(quote),
                "text_as_at": d["date"],
                "url": d["url"],
                "corpus_version_id": d["version_id"],
                "coded": "by reading" if kind in {CAP, TOTAL, SMALL, NUM, IMPACT, USE} else "by pattern",
            }
        )

    wanted = defaultdict(list)
    for r in RULES:
        wanted[r[0]].append(r[1:])
    for plan, d in read.items():
        cl = clauses(d["text"])
        body = cl["5.4"][1]
        for use, (pat, unit) in CAPS.items():
            m = re.search(pat, body, re.I)
            g = [x.replace(",", "") for x in m.groups()] if m else []
            cap_rows.append(
                {
                    "plan": short(plan),
                    "use": use,
                    "limit": f"{g[0]}% or {g[1]}" if len(g) == 2 else (g[0] if g else ""),
                    "limit_m2": g[-1] if g and unit != "bedrooms" else "",
                    "share_percent": g[0] if len(g) == 2 else "",
                    "unit": unit,
                    "found": bool(m),
                    "text_as_at": d["date"],
                    "url": d["url"],
                }
            )
        for number, sub, kind, used, limit in wanted.pop(short(plan), []):
            head, text = cl[number]
            quote = subclause(text, sub) if sub else text[text.index(head) + len(head) :].strip()
            aim = "protect existing centres" if CENTRES.search(text) else "other or not stated"
            rule(plan, d, f"cl {number}" + (f"({sub})" if sub else ""), kind, used, limit, aim, quote)
        for number, (head, text) in cl.items():
            q = "whether the development is consistent with the hierarchy of centres"
            if q in text:
                if not re.search(r"\(3\) .*\(b\) whether the development is consistent with the hierarchy", text):
                    raise SystemExit(f"check the locator: {plan} cl {number}")
                rule(plan, d, f"cl {number}(3)(b)", HIER, "all development", "", "protect existing centres", q)
            if SEPARATION.search(head):
                who = "; ".join(u for u in ("restricted premises", "sex services premises") if u in head.lower())
                start = re.search(r"\(\d\) (?!The objective).*", text)
                rule(plan, d, f"cl {number}", "separation rule", who, "", "amenity", start[0] if start else text)
        for (zone, _), sections in land_use_table(d["text"]).items():
            for o in sections.get("Objectives of zone", []):
                o = o.lstrip("•* ").strip()
                if RIVAL.search(o) and CENTRE_WORD.search(o) and not NOT_CENTRE.search(o):
                    rule(plan, d, f"Land Use Table, Zone {zone}, item 1", "zone objective", "all development", "",
                         "protect existing centres", o)  # fmt: skip
    if wanted:
        raise SystemExit(f"rules for plans not read: {sorted(wanted)}")
    for r in rule_rows:
        d = next(x for n, x in read.items() if short(n) == r["plan"])
        if r["quote"] not in flat(d["text"]):
            raise SystemExit(f"quote not found word for word: {r['plan']} {r['locator']}")
    write("nsw_planning_size_limits.csv", cap_rows)
    write("nsw_planning_restrictions.csv", rule_rows)
    print(Counter(r["type"] for r in rule_rows))


if __name__ == "__main__":
    main()
