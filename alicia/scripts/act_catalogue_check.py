"""Which ACT laws in force the ACT catalogue misses (DECISIONS E-605, E-606).

The ACT catalogue (``act_catalogue.csv``, built by ``state_catalogues.py`` from the register's in-force lists that the
owner saved on 12 November 2026) turned out to lack Acts in force. The register's in-force lists sit under
``/results``, which its robots.txt disallows, so this script builds a full list another way, from pages robots.txt
allows (with its 10-second crawl delay):

1. the register's chronological tables of Ordinances (1911 to 1989) and Acts (1989 to 2019), which mark each law
   repealed or not (``/Static/UsefulResources/Tables/``);
2. its notification lists of Acts for 2020 onwards (``/notifications``);
3. for each law that is in neither the catalogue nor marked repealed in the tables, the law's own register page
   (``/a/<year-number>/``), which says whether it is in force now. The tables are not kept up to date for repeals
   after they were compiled, so this check matters: 5 of the 18 laws they show as unrepealed have since gone.

Laws inherited from New South Wales (such as the Crimes Act 1900) are not in the tables, so a missing one of those
would not be found. Each law found gets a call by hand (``CALLS``): Y where it holds a business requirement (with the
requirement ids), N with the reason.

The same pages also list the subordinate laws and disallowable instruments (the register's tables of them to 2019 and
its notification lists from 2020), which the E-606 recheck searched by title for the ACT gaps, since many ACT duties
sit in a declaration or code of practice made under an Act (such as the community pharmacy and cooling tower
declarations under the Public Health Act 1997). Their titles are written to ``act_instruments.csv``, with whether the
tables mark each repealed; the tables' marks are not kept up to date, so check a law's register page before relying
on one.

Outputs: ``data/processed/legislation/act_catalogue_missing.csv`` and ``act_instruments.csv``. Raw pages are kept, not
committed, in ``data/raw/state_registers/act_register/``.

Usage (in alicia/):
    uv run python scripts/act_catalogue_check.py fetch   # about 50 minutes; resumes where it stopped
    uv run python scripts/act_catalogue_check.py build
"""

from __future__ import annotations

import csv
import html
import re
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
LEG = ROOT / "data" / "processed" / "legislation"
RAW = ROOT / "data" / "raw" / "state_registers" / "act_register"
OUT = LEG / "act_catalogue_missing.csv"
INSTRUMENTS = LEG / "act_instruments.csv"
BASE = "https://www.legislation.act.gov.au"
HEADERS = {"User-Agent": "alicia-research/0.1 (non-commercial research)"}
DELAY = 10  # robots.txt: Crawl-delay: 10
FIRST_NOTIFIED_YEAR = 2020  # the tables end with 2019

# Calls made by hand on 4 and 7 December 2026, from each law's current text on the register.
CALLS = {
    "A1927-14": ("Y", "act-tobacco-retail-notification", "Tobacco sellers' licence (E-603)"),
    "A1930-21": ("N", "", "Courts: the Magistrates Court's jurisdiction and procedure"),
    "A1932-20": ("N", "", "An offence of trespass on territory land that applies to everyone"),
    "A1950-15": ("Y", "act-unclaimed-money-return", "Companies' returns and payments of unclaimed money (E-605)"),
    "A1971-30": ("Y", "act-electrical-article-approval",
                 "Approval of prescribed electrical articles before sale (E-605)"),
    "A1977-17": ("N", "", "Drivers' alcohol and drug offences; no duty on businesses"),
    "A1985-8": ("N", "", "Establishes the Public Trustee and Guardian"),
    "A1985-27": ("N", "", "Limits the Red Cross's and hospitals' liability for infected blood where donors' "
                          "declarations are taken; no business duty"),
    "A1986-52": ("N", "", "Domestic violence agencies (a public body)"),
    "A1987-71": ("N", "", "Establishes the Canberra Institute of Technology"),
    "A1991-34": ("N", "", "Rules of evidence"),
    "A1992-64": ("Y", "act-sex-work-business-registration",
                 "Registration of commercial brothels and escort agencies (E-605)"),
    "A2003-36": ("Y", "act-apprenticeship-registration", "Training contracts for apprentices and trainees (E-606)"),
}


def get(client: httpx.Client, url: str, **kw) -> bytes:
    time.sleep(DELAY)
    for attempt in range(4):
        try:
            r = client.request(kw.pop("method", "GET"), url, timeout=120, **kw)
            if r.status_code < 500:
                r.raise_for_status()
                return r.content
        except httpx.HTTPError:
            pass
        time.sleep(DELAY * (attempt + 1))
    raise SystemExit(f"could not fetch {url}")


def fetch() -> None:
    (RAW / "tables").mkdir(parents=True, exist_ok=True)
    (RAW / "status").mkdir(exist_ok=True)
    with httpx.Client(headers=HEADERS, follow_redirects=True) as client:
        for page in ("Ords_tables.html", "Acts_tables.html"):
            path = RAW / page
            if not path.exists():
                path.write_bytes(get(client, f"{BASE}/Static/UsefulResources/Tables/{page}"))
            for link in sorted(set(re.findall(r'href="(/Static/UsefulResources/Tables/(?:ord|acts)\d{4}\.PDF)"',
                                              path.read_text("utf-8", errors="replace")))):
                out = RAW / "tables" / link.rsplit("/", 1)[1]
                if not out.exists():
                    out.write_bytes(get(client, BASE + link))
                    print("table", out.name)
        for year in range(FIRST_NOTIFIED_YEAR, time.localtime().tm_year + 1):
            out = RAW / f"notified_acts_{year}.html"
            if not out.exists():
                out.write_bytes(get(client, f"{BASE}/notifications", method="POST",
                                    data={"category": "cAct", "year": str(year)}))
                print("notifications", year)
        for law in candidates():
            out = RAW / "status" / f"{law['register_id']}.html"
            if not out.exists():
                out.write_bytes(get(client, law["url"]))
                print("status", law["register_id"])
        (RAW / "instrument_tables").mkdir(exist_ok=True)
        for page in ("DIs_tables.html", "SLs_tables.html"):
            path = RAW / page
            if not path.exists():
                path.write_bytes(get(client, f"{BASE}/Static/UsefulResources/Tables/{page}"))
            for link in sorted(set(re.findall(r'href="(/Static/UsefulResources/Tables/(?:dis|sls)\d{4}\.(?:pdf|PDF))"',
                                              path.read_text("utf-8", errors="replace")))):
                out = RAW / "instrument_tables" / link.rsplit("/", 1)[1]
                if not out.exists():
                    out.write_bytes(get(client, BASE + link))
                    print("table", out.name)
        for kind, category in (("sub", "cSub"), ("dis", "cDis")):
            for year in range(FIRST_NOTIFIED_YEAR, time.localtime().tm_year + 1):
                out = RAW / f"notified_{kind}_{year}.html"
                if not out.exists():
                    out.write_bytes(get(client, f"{BASE}/notifications", method="POST",
                                        data={"category": category, "year": str(year)}))
                    print("notifications", kind, year)


def norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def parse_tables(folder: Path) -> list[dict]:
    """The entries of the register's chronological tables in a folder: number, title and the right-hand column."""
    entry = re.compile(r"^\s{0,6}(\d{1,3})(\s?[*†])?\s{2,}(\S.*)$")
    stop = re.compile(r"^\s*(notified|made|commenced|gazetted|ss? \d|sch|pt |remainder|Gaz|as amended|amended|"
                      r"modified|registered|taken|date of)", re.I)
    laws = []
    for pdf in sorted(folder.glob("*.[pP][dD][fF]")):
        kind, year = re.match(r"(ord|acts|dis|sls)(\d{4})", pdf.name, re.I).groups()
        kind = kind.lower()
        text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
        cur = None
        for line in text.split("\n"):
            m = entry.match(line)
            if m:
                if cur:
                    laws.append(cur)
                parts = re.split(r"\s{3,}", m.group(3).strip())
                cur = {"kind": kind, "year": year, "no": m.group(1), "title": parts[0],
                       "right": " ".join(parts[1:]), "cwlth": "†" in (m.group(2) or ""), "open": True}
                continue
            if cur and cur["open"]:
                s = line.strip()
                if not s or stop.match(s):
                    cur["open"] = False
                    continue
                parts = re.split(r"\s{3,}", s)
                cur["title"] += " " + parts[0]
                cur["right"] += " " + " ".join(parts[1:])
        if cur:
            laws.append(cur)
    return laws


def marked_repealed(r: dict) -> tuple[str, bool]:
    """A table entry's title without its status words, and whether the table marks it repealed."""
    title = re.sub(r"\s+", " ", r["title"]).strip()
    repealed = bool(re.search(r"\((repealed|expired|lapsed|disallowed)\)", title)) or bool(
        re.search(r"repealed|expired|lapsed|disallowed", r["right"], re.I))
    title = re.sub(r"\s*\((repealed|expired|lapsed|never commenced|disallowed)\)\s*", " ", title).strip()
    return title, repealed


def table_laws() -> list[dict]:
    """Every Ordinance and Act in the chronological tables, with its current name and whether it is marked
    repealed. Entries marked † are Commonwealth-administered and set aside, as are the Commonwealth's Ordinances made
    after self-government (1990 on)."""
    out = []
    for r in parse_tables(RAW / "tables"):
        if r["cwlth"] or (r["kind"] == "ord" and int(r["year"]) >= 1990):
            continue
        title = re.sub(r"\s+", " ", r["title"]).strip()
        renamed = re.search(r"\(renamed as (.+?)\)\s*$", title)
        repealed = bool(re.search(r"\((repealed|expired|lapsed)\)", title)) or "repealed" in r["right"].lower()
        title = re.sub(r"\s*\((repealed|expired|lapsed|never commenced|disallowed)\)\s*", " ", title).strip()
        out.append({"register_id": f"A{r['year']}-{r['no']}", "name": renamed.group(1) if renamed else title,
                    "listed_in": f"{'Ordinances' if r['kind'] == 'ord' else 'Acts'} table {r['year']}",
                    "repealed": repealed})
    return out


def notified_laws() -> list[dict]:
    out = []
    for path in sorted(RAW.glob("notified_acts_*.html")):
        year = path.stem.rsplit("_", 1)[1]
        text = path.read_text("utf-8", errors="replace")
        for m in re.finditer(r'<a href="/a/(\d{4}-\d+)/">A\d{4}-\d+</a>\s*</td>\s*<td>(.*?)</td>', text, re.S):
            name = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(2)))).strip()
            out.append({"register_id": f"A{m.group(1)}", "name": name, "listed_in": f"Acts notified in {year}",
                        "repealed": False})
    return out


def instrument_titles() -> list[dict]:
    """Every subordinate law (SL) and disallowable instrument (DI) in the register's tables (to 2019) and notification
    lists (from 2020), with whether the tables mark it repealed. Commonwealth-administered (†) entries are set aside."""
    out = []
    for r in parse_tables(RAW / "instrument_tables"):
        if r["cwlth"]:
            continue
        title, repealed = marked_repealed(r)
        pre = "DI" if r["kind"] == "dis" else "SL"
        name = "Disallowable instruments" if pre == "DI" else "Subordinate laws"
        out.append({"register_id": f"{pre}{r['year']}-{r['no']}", "title": title,
                    "listed_in": f"{name} table {r['year']}", "marked_repealed": "yes" if repealed else "no"})
    for path in sorted(RAW.glob("notified_*_*.html")):
        kind, year = path.stem.split("_")[1:]
        if kind not in ("sub", "dis"):
            continue
        text = path.read_text("utf-8", errors="replace")
        link = r'<a href="/(di|sl)/(\d{4}-\d+)/">(?:DI|SL)\d{4}-\d+</a>\s*</td>\s*<td>(.*?)</td>'
        for m in re.finditer(link, text, re.S):
            title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(3)))).strip()
            out.append({"register_id": f"{m.group(1).upper()}{m.group(2)}", "title": title,
                        "listed_in": f"{'Disallowable instruments' if kind == 'dis' else 'Subordinate laws'} notified "
                                     f"in {year}", "marked_repealed": "no"})
    return out


SERIES = re.compile(r"\b(Amendment|Repeal|Consequential|Transitional|Validation|Appropriation|Statute Law)\b|"
                    r"No Ordinance", re.I)


def candidates() -> list[dict]:
    with (LEG / "act_catalogue.csv").open(encoding="utf-8") as fh:
        cat = list(csv.DictReader(fh))
    ids = {r["register_id"] for r in cat}
    names = {norm(r["name"]) for r in cat}
    seen, out = set(), []
    for law in table_laws() + notified_laws():
        rid = law["register_id"]
        if law["repealed"] or rid in ids or norm(law["name"]) in names or SERIES.search(law["name"]) or rid in seen:
            continue
        seen.add(rid)
        law["url"] = f"{BASE}/a/{rid[1:]}/"
        out.append(law)
    return out


def status(rid: str) -> str:
    path = RAW / "status" / f"{rid}.html"
    if not path.exists():
        return "not checked"
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", path.read_text("utf-8", errors="replace")))
    m = re.search(r"Status (Repealed|Expired|Current)", text)
    if m:
        return m.group(1).lower().replace("current", "in force")
    return "repealed" if "Repealed law" in text else "in force"


def build() -> None:
    rows = []
    for law in candidates():
        st = status(law["register_id"])
        call, reqs, reason = CALLS.get(law["register_id"], ("", "", ""))
        if st in ("repealed", "expired"):
            call, reqs, reason = "", "", f"Not in force ({st} on the register)"
        rows.append({"register_id": law["register_id"], "name": law["name"], "listed_in": law["listed_in"],
                     "status": st, "url": law["url"], "call": call, "requirements": reqs, "reason": reason})
    rows.sort(key=lambda r: (r["status"] != "in force", r["register_id"]))
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    live = [r for r in rows if r["status"] == "in force"]
    print(f"{len(rows)} laws outside the catalogue and not marked repealed in the tables; {len(live)} in force "
          f"({sum(r['call'] == 'Y' for r in live)} with business requirements). Wrote {OUT.relative_to(ROOT)}")
    uncalled = [r["register_id"] for r in live if not r["call"]]
    if uncalled:
        print("in force but not yet called:", ", ".join(uncalled))
    inst = instrument_titles()
    if inst:
        with INSTRUMENTS.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(inst[0]))
            w.writeheader()
            w.writerows(inst)
        print(f"{len(inst)} subordinate laws and disallowable instruments listed "
              f"({sum(r['marked_repealed'] == 'no' for r in inst)} not marked repealed). "
              f"Wrote {INSTRUMENTS.relative_to(ROOT)}")


if __name__ == "__main__":
    {"fetch": fetch, "build": build}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
