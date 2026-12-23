"""Who administers each Act: read the governments' own lists into one table (DECISIONS E-803).

Usage: uv run python scripts/act_administration.py build        parse the saved lists
       uv run python scripts/act_administration.py commonwealth  ask the Federal Register (about 2 minutes)

The lists are saved by hand in ``data/raw/act_administration/`` (not committed) under the names in ``FILES``, from the
addresses in ``regulation-register/responsible-departments.json``, which also records each list's date and licence.
``build`` writes ``data/processed/legislation/act_administration.csv``: one row for each Act and minister, in the
list's own words. ``commonwealth`` writes ``cth_administering_departments.csv`` beside it, for the federal laws the
register cites. The Industry lens matches the register's laws to both (``alicia.register.responsibility``).

New South Wales, Victoria and South Australia name only a minister against each Act. Their departments come from
``responsible-departments.json``, so the ``department`` column is empty for them here.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
import subprocess
import time
import urllib.request
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from alicia.register.requirements import load_requirements
from alicia.register.responsibility import ACTS, COMMONWEALTH, SETTINGS, frl_id

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "act_administration"
FILES = {
    "NSW": "nsw.txt",
    "VIC": "vic_general_order_4_dec_2026.pdf",
    "QLD": "qld.docx",
    "SA": "sa.pdf",
    "WA": "wa.pdf",
    "TAS": "tas.html",
    "NT": "nt.pdf",
}
FIELDS = ("jurisdiction", "act", "department", "minister", "limits")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
ACT = re.compile(r"^\*?(.*?\b(?:Act|Code|Law|Ordinance)s?(?: \(No\.? ?\d+\))?(?: Amendment Act)? (\d{4}))\b(.*)$")
LIMIT_CHARS = 160
API = "https://api.prod.legislation.gov.au/v1/titles('{id}')?$expand=administeringDepartments&$select=id,name,isInForce"

Row = tuple[str, str, str, str]  # act, department, minister, limits


def tidy(s: str) -> str:
    s = s.replace("\u2019", "'").replace("\u2011", "-").replace("\xa0", " ")
    return re.sub(r"\s+", " ", re.sub(r"\s{2,}\d{1,2}$", "", s)).strip()


def pdf_text(path: Path, *options: str) -> str:
    return subprocess.run(
        ["pdftotext", "-layout", *options, str(path), "-"], capture_output=True, text=True, check=True
    ).stdout


def act_row(text: str, department: str | None, minister: str | None, limits: str | None = None) -> list[Row]:
    m = ACT.match(tidy(text))
    if not m:
        return []
    return [(tidy(m[1]), tidy(department or ""), tidy(minister or ""), tidy(m[3] if limits is None else limits))]


def new_south_wales(path: Path) -> list[Row]:
    """The Administration of Acts Order: a minister at the margin, then a row for each Act."""
    office = re.compile(r"(Minister for|Attorney General|Premier|Treasurer|Special Minister|Deputy Premier)")
    out, minister = [], None
    for line in path.read_text("utf-8").split("\n"):
        if re.match(r"^\S", line):
            minister = tidy(line) if office.match(line) else None
            continue
        cells = [c for c in re.split(r" {2,}", line.strip()) if c]
        if cells and minister and cells[0] == minister:
            cells = cells[1:]
        m = ACT.match(tidy(cells[0])) if cells else None
        if minister and m:
            number = re.sub(r"^\s*(\((\d{4} )?No \d+\)|No \d+)", "", m[3])
            out += act_row(cells[0], None, minister, f"{number} {' '.join(cells[1:])}")
    return out


def victoria(path: Path) -> list[Row]:
    """The General Order: one minister to a page heading, with any limits as bullets under the Act."""
    office = re.compile(r"^(Attorney-General|Premier|Treasurer|(Assistant )?Minister for .+)$")
    out, minister = [], None
    for page in pdf_text(path).split("\f"):
        lines = [x for x in page.split("\n") if x.strip()]
        if lines and office.match(lines[0].strip()):
            minister = tidy(lines.pop(0))
        for i, line in enumerate(lines):
            m = ACT.match(tidy(line))
            if not (minister and m) or re.match(r"\s{3,}|\s*[(•]", line):
                continue
            limits = m[3].replace("—", "–")
            if re.search(r"[–—-]|Except", m[3]) and i + 1 < len(lines):
                limits += " " + lines[i + 1].strip(" •")
            out += act_row(line, None, minister, limits)
    return out


def queensland(path: Path) -> list[Row]:
    """One table. A blank minister or unit cell carries the one above."""
    body = ElementTree.fromstring(zipfile.ZipFile(path).read("word/document.xml"))
    out, minister, department = [], "", ""
    for tr in next(body.iter(W + "tbl")).findall(W + "tr")[1:]:
        cells = [
            [tidy("".join(t.text or "" for t in p.iter(W + "t"))) for p in tc.findall(W + "p")]
            for tc in tr.findall(W + "tc")
        ]
        if len(cells) < 4:
            continue
        if any(cells[0]):
            minister, department = " ".join(x for x in cells[0] if x), ""
        if any(cells[3]):
            department = next(x for x in cells[3] if x)
        for act in cells[2]:
            out += act_row(act, department, minister)
    return out


def south_australia(path: Path) -> list[Row]:
    """Act and minister in 2 columns, both wrapped."""
    office = r"(?:Minister for|Attorney-General|Premier|Treasurer|Deputy Premier|Special Minister)"
    both = re.compile(rf"^(\S.*?)\s+({office}.*)$")
    out = []
    for page in pdf_text(path).split("\f"):
        if "In order of Minister" in page:  # the same list again, by minister
            page, last = page.split("In order of Minister")[0], True
        else:
            last = False
        act = minister = ""
        for line in page.split("\n"):
            m = both.match(line)
            if m:
                out += act_row(act, None, minister) if act else []
                act, minister = m[1], m[2]
            elif line.strip() and act and not line.strip().isdigit():  # a wrapped line, not the page number
                if len(line) - len(line.lstrip()) > 30:
                    minister += " " + line.strip()
                else:
                    parts = re.split(r" {2,}", line.strip(), maxsplit=1)
                    act += " " + parts[0]
                    minister += " " + parts[1] if len(parts) > 1 else ""
        out += act_row(act, None, minister) if act else []
        if last:
            break
    return out


# 3 entries whose lines the layout runs together, read from the list by eye.
WA_BY_EYE = (
    ("Unclaimed Money Act 1990", "Department of Treasury and Finance", "Treasurer"),
    (
        "Vocational Education and Training Act 1996",
        "Department of Training and Workforce Development",
        "Minister for Skills and TAFE",
    ),
    (
        "Building and Construction Industry Training Fund and Levy Collection Act 1990",
        "Building and Construction Industry Training Board",
        "Minister for Skills and TAFE",
    ),
)


def western_australia(path: Path) -> list[Row]:
    """Ministers' names in capitals at the margin, then the portfolio, agencies at a small indent, then Acts."""
    out: list[Row] = []
    minister = department = held = None
    lines = pdf_text(path).replace("\f", "\n").split("\n")

    def flush() -> None:
        nonlocal held, out
        if held:
            out += act_row(held, department, minister)
        held = None

    for n, line in enumerate(lines):
        if not line.strip() or re.match(r"^\s*\d+$", line):
            continue
        indent, s = len(line) - len(line.lstrip()), line.strip()
        if indent == 0 and s.isupper() and len(s) > 6:
            flush()
            continue
        whole = held and ACT.match(tidy(held)) and held.count("(") == held.count(")")
        if held and not (whole and not re.match(r"[a-z(]", s)):  # the Act's name goes on
            held += " " + s
            continue
        flush()
        if re.search(r", Department of(?: the)?$", s):
            indent = 6
        after = next((x.strip() for x in lines[n + 1 :] if x.strip()), "")
        undated = re.search(r"\bAct\b|\(Imp\)", s) and not ACT.match(tidy(s)) and not re.match(r"Act|\(", after)
        if indent < 11 and undated:  # an Act with no year we can read
            continue
        goes_on = "(" in s and re.match(r"Act|\(|Provisions", after)
        if ACT.match(tidy(s)) or indent >= 11 or goes_on:
            held = s
        elif 3 <= indent <= 10 or re.search(r"(Commission|Board|Authority)$", s):
            department = re.sub(r"^(.*), (Department of(?: the)?)$", r"\2 \1", s)
        else:  # the portfolio, under the minister's full title
            minister = s if re.match(r"Premier|Deputy|Treasurer|Attorney", s) else f"Minister for {s}"
            department = None
    flush()
    return out + [(*row, "") for row in WA_BY_EYE]


def tasmania(path: Path) -> list[Row]:
    """PART n - minister, then the department in capitals, then its Acts."""
    t = re.sub(r"<(br|/p|/div|/td|/tr|/h\d|/li)[^>]*>", "\n", path.read_text("utf-8"))
    t = re.sub(r"(PART \d+\w* - )", r"\n\1", html.unescape(re.sub(r"<[^>]+>", "", t)))
    out, minister, department = [], None, None
    for line in (tidy(x) for x in t.split("\n")):
        m = re.match(r"^PART \d+\w* - (.+?)(?:\[|$)", line)
        if m:
            minister, department = m[1], None
        elif minister and line.isupper() and len(line) > 8 and not re.search(r"SCHEDULE|\d", line):
            department = re.sub(r"\b(And|Of|The|For)\b", lambda w: w[0].lower(), line.title())
        elif minister:
            out += act_row(line, department, minister)
    return out


def northern_territory(path: Path) -> list[Row]:
    """The left-hand column holds the Acts; agencies and ministers are headings above them."""
    column = pdf_text(path, "-x", "0", "-y", "0", "-W", "300", "-H", "842", "-f", "4")
    lines = [tidy(x) for x in column.replace("\f", "\n\n").split("\n")]
    wide = [tidy(x) for x in pdf_text(path, "-f", "4").split("\n")]

    def full(s: str) -> str:  # a heading can run past the column
        return min((x for x in wide if x.startswith(s)), key=len, default=s)

    office = re.compile(r"^(Minister for|Chief Minister|Deputy Chief|Treasurer|Attorney-General(?!'s))")
    out, minister, department, held, depth = [], None, None, "", 0
    for i, s in enumerate(lines):
        after = lines[i + 1] if i + 1 < len(lines) else ""
        if not s:
            wrapped = held and not ACT.match(held) and re.match(r"^Act \d|^\(", after)
            held = held if wrapped else ""
        elif s.startswith(("Schedule 2", "government and")):
            continue
        elif depth or (not held and s.startswith("(")):  # limits on the Act above
            depth += s.count("(") - s.count(")")
        elif office.match(s) and not lines[i - 1]:
            minister, held = full(s), ""
        elif not lines[i - 1] and not after and not ACT.match(s):
            department, held = full(s), ""
        else:
            held = f"{held} {s}".strip()
            if ACT.match(held) and held.count("(") <= held.count(")"):
                out += act_row(held, department, minister)
                held = ""
    return out


READERS = {
    "NSW": new_south_wales,
    "VIC": victoria,
    "QLD": queensland,
    "SA": south_australia,
    "WA": western_australia,
    "TAS": tasmania,
    "NT": northern_territory,
}


def build() -> None:
    settings = json.loads(SETTINGS.read_text("utf-8"))["jurisdictions"]
    rows = []
    for state, reader in READERS.items():
        path = RAW / FILES[state]
        if not path.exists():
            raise SystemExit(f"{path} is missing: save it from {settings[state]['source']['url']}")
        got = list(dict.fromkeys(reader(path)))
        # A later supplement read by eye replaces the list's entries for the Acts it names.
        for act, ministers in settings[state].get("supplement", {}).get("acts", {}).items():
            if {r[2] for r in got if r[0] == act} != set(ministers):
                print(f"{state}: the supplement changes {act}")
                got = [r for r in got if r[0] != act] + [(act, "", m, "") for m in ministers]
        rows += [(state, *r[:3], r[3][:LIMIT_CHARS]) for r in got]
        print(f"{state}: {len({r[0] for r in got}):,} Acts, {len({r[2] for r in got})} ministers")
    with ACTS.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(FIELDS)
        w.writerows(rows)  # in each list's own order: where several ministers share an Act, the list's first leads
    print(f"{len(rows):,} rows in {ACTS.relative_to(ROOT)}")


def commonwealth() -> None:
    laws = {}
    for q in load_requirements().requirements:
        for law in q.laws if q.jurisdiction == "CTH" else ():
            if frl_id(law.register_url):
                laws.setdefault(frl_id(law.register_url), law.title)
    rows = []
    for title_id in sorted(laws):
        with urllib.request.urlopen(API.format(id=title_id).replace(" ", "%20"), timeout=60) as r:
            title = json.load(r)
        departments = [" ".join(d["name"].split()) for d in title.get("administeringDepartments") or []]
        rows += [(title_id, title["name"], d) for d in departments]
        time.sleep(0.3)
    write_commonwealth(rows)


def write_commonwealth(rows: list[tuple[str, str, str]]) -> None:
    with COMMONWEALTH.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(("register_id", "act", "department"))
        w.writerows(rows)
    print(f"{len(rows):,} rows for {len({r[0] for r in rows})} titles in {COMMONWEALTH.relative_to(ROOT)}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=["build", "commonwealth"])
    {"build": build, "commonwealth": commonwealth}[p.parse_args().step]()
