"""Recount the regulator counts in ``regulation-register/compliance-counts.json`` that come from open data files
(DECISIONS E-705), and check them against the file.

Usage (from ``alicia/``)::

    uv run python scripts/regulator_counts.py            # download any missing file, recount, compare
    uv run python scripts/regulator_counts.py --offline  # recount only from files already in data/raw/

The raw files go to ``data/raw/regulator_counts/`` and are not committed (the ASIC files are about 80 MB zipped).
Counts read from web pages or reports (the modern slavery register's search, the Clean Energy Regulator's register
page, Treasury and FIRB reports) are not recounted here; each entry in the JSON names its page and figure.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "regulator_counts"
COUNTS = ROOT / "regulation-register" / "compliance-counts.json"

FILES = {
    "oric": (
        "oric_2026-11-08.csv",
        "https://data.gov.au/data/dataset/2c072eed-d6d3-4f3a-a6d2-8929b0c78682/resource/"
        "6b892e8b-0e92-49d7-8178-7e5fd8faf546/download/8-november-2026-dataset.csv",
    ),
    "names": (
        "business_names_202611.zip",
        "https://data.gov.au/data/dataset/bc515135-4bb6-4d50-957a-3713709a76d3/resource/"
        "45eddcf9-07c1-4c5c-a1aa-ff109a033977/download/business_names_202611.zip",
    ),
    "companies": (
        "company_202612.zip",
        "https://data.gov.au/data/dataset/7b8656f9-606d-4337-af29-66b89b2eeefb/resource/"
        "d6d03876-71a4-4e82-8c77-2e4df5da4236/download/company_202612.zip",
    ),
    "qld_ea": (
        "qld_ea_register.xlsx",
        "https://storagesolutiondocsprod.blob.core.windows.net/register-documents-ea/ea-register.xlsx",
    ),
    "fbt": (
        "ts24fbt02selecteditemsbyindustrytaxablestatus.xlsx",
        "https://data.gov.au/data/dataset/faea4485-f407-457d-97f8-3f0822ccd654/resource/"
        "9a43ee13-3ce5-47ff-acc9-13540349f136/download/ts24fbt02selecteditemsbyindustrytaxablestatus.xlsx",
    ),
}
FY_START, FY_END = dt.date(2024, 7, 1), dt.date(2025, 7, 1)  # new registrations: the 2024-25 financial year


def path(key: str, offline: bool) -> Path:
    name, url = FILES[key]
    p = RAW / name
    if not p.exists():
        if offline:
            raise SystemExit(f"missing {p}; run without --offline to download it")
        RAW.mkdir(parents=True, exist_ok=True)
        print(f"downloading {url}")
        urllib.request.urlretrieve(url, p)
    return p


def date(s: str) -> dt.date | None:
    try:
        return dt.datetime.strptime(s.strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def in_fy(s: str) -> bool:
    d = date(s)
    return d is not None and FY_START <= d < FY_END


def tsv_rows(zpath: Path):
    z = zipfile.ZipFile(zpath)
    with io.TextIOWrapper(z.open(z.infolist()[0]), encoding="utf-8-sig", errors="replace") as f:
        head = f.readline().rstrip("\n").split("\t")
        for line in f:
            if line.strip():
                yield dict(zip(head, line.rstrip("\n").split("\t"), strict=False))


def oric(offline: bool) -> dict:
    with path("oric", offline).open(encoding="cp1252", newline="") as f:
        rows = list(csv.DictReader(f))
    return {"cth-catsi-corporation-reporting": {"count": sum(r["Status Reason"] == "Registered" for r in rows)}}


def names(offline: bool) -> dict:
    n = new = 0
    for r in tsv_rows(path("names", offline)):
        n += r["BN_STATUS"] == "Registered"
        new += in_fy(r["BN_REG_DT"])
    return {"cth-business-name-registration": {"count": n, "new_a_year": new}}


def companies(offline: bool) -> dict:
    latest: dict[str, tuple[str, str]] = {}
    for r in tsv_rows(path("companies", offline)):
        latest[r["ACN"]] = (r["Status"], r["Date of Registration"])  # one row per name: the status repeats
    n = sum(s == "REGD" for s, _ in latest.values())
    new = sum(in_fy(d) for _, d in latest.values())
    return {"cth-asic-annual-review-fee": {"count": n, "new_a_year": new}}


def fbt(offline: bool) -> dict:
    import openpyxl

    ws = openpyxl.load_workbook(path("fbt", offline), read_only=True, data_only=True)["Table 2"]
    by: dict[str, int] = {}
    for row in ws.iter_rows(values_only=True):
        if row and row[0] == "Taxable" and isinstance(row[2], (int, float)):
            letter = str(row[1]).split(".")[0].strip().upper()
            by[letter if letter != "Z" else "other"] = int(row[2])
    return {"cth-fringe-benefits-tax": {"groups": by}}


# The Queensland register's industry for each prescribed environmentally relevant activity (ERA), matched to the
# ANZSIC division it mostly falls in; industries that span divisions spread over the rule's own classes.
QLD_EA_DIVISIONS = {
    "Waste & Resource Recovery": "D",
    "Sewage Treatment": "D",
    "Water Treatment": "D",
    "Energy": "D",
    "Extractive": "B",
    "Minerals": "B",
    "Coal": "B",
    "Chemical": "C",
    "Manufacturing": "C",
    "Food Production": "C",
    "Transport": "I",
    "Aquaculture": "A",
    "Reef": "A",
}


def qld_ea(offline: bool) -> dict:
    import openpyxl

    ws = openpyxl.load_workbook(path("qld_ea", offline), read_only=True)["ea-register"]
    by: dict[str, int] = {}
    for row in list(ws.iter_rows(values_only=True))[1:]:
        if row[1] == "Prescribed ERA" and row[4] == "Granted":
            key = QLD_EA_DIVISIONS.get(row[6] or "", "other")
            by[key] = by.get(key, 0) + 1
    return {"qld-environment-protection-licence": {"groups": by}}


def main(argv: list[str]) -> int:
    offline = "--offline" in argv
    got: dict[str, dict] = {}
    for f in (oric, fbt, qld_ea, names, companies):
        got.update(f(offline))
    file = {e["requirement"]: e for e in json.loads(COUNTS.read_text("utf-8"))["counts"]}
    bad = 0
    for rid, g in got.items():
        e = file[rid]
        if "groups" in g:
            have = {}
            for grp in e["groups"]:
                cls = grp["classes"]
                key = "other" if cls in ("all", "register") else cls["divisions"][0]
                have[key] = grp["count"]
            ok = have == g["groups"]
            print(f"{rid}: {sum(g['groups'].values()):,} by division {'matches' if ok else 'DIFFERS: ' + str(g)}")
        else:
            have = {"count": sum(grp["count"] for grp in e["groups"])}
            if "new_a_year" in g:
                have["new_a_year"] = e.get("new_a_year")
            ok = have == g
            print(f"{rid}: {g} {'matches' if ok else 'DIFFERS from the file: ' + str(have)}")
        bad += not ok
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
