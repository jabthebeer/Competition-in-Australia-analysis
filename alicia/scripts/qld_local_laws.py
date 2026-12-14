"""Step Q-1 of docs/plan_councils_qld.md: list every Queensland council's local laws (DECISIONS E-374).

Usage (in alicia/):
  uv run python scripts/qld_local_laws.py crawl [council ...]  # find local-laws pages and their documents
  uv run python scripts/qld_local_laws.py fetch     # cache each local law's text (law_text.fetch_doc)
  uv run python scripts/qld_local_laws.py build     # write data/processed/legislation/qld_local_laws.csv
  uv run python scripts/qld_local_laws.py activities  # business activities each council prescribes (step Q-2)
  uv run python scripts/qld_local_laws.py coverage    # what was read and filed for each of the 77 councils

Each council's own website is read, starting from its home page and following links whose address or words name
local laws, up to 30 pages for each council. Sites that refuse automated requests are recorded as blocked and are
not worked around (data licensing approach, 2 December 2026); so are the state's local laws database pages and the
Government Gazette PDFs. Crawl results go in data/raw/qld_local_laws/crawl.json and the texts in data/raw/law_text/
(neither committed). Only metadata and short titles are written to the CSV.
"""

from __future__ import annotations

import collections
import concurrent.futures as cf
import csv
import hashlib
import html
import json
import re
import subprocess
import sys
import urllib.parse as up
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).parent))
import law_text  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/qld_local_laws"
OUT = ROOT / "data/processed/legislation/qld_local_laws.csv"

# Home pages where the council's name does not give the address (checked 2 December 2026).
HOMES = {
    "Barcaldine": "https://www.barcaldinerc.qld.gov.au/",
    "Blackall Tambo": "https://www.btrc.qld.gov.au/",
    "Central Highlands (Qld)": "https://www.chrc.qld.gov.au/",
    "Goondiwindi": "https://www.grc.qld.gov.au/",
    "Mareeba": "https://msc.qld.gov.au/",
    "Northern Peninsula Area": "https://www.nparc.qld.gov.au/",
    "Rockhampton": "https://www.rockhamptonregion.qld.gov.au/",
    "Tablelands": "https://www.trc.qld.gov.au/",
    "Toowoomba": "https://www.tr.qld.gov.au/",
    "Torres Strait Island": "https://www.tsirc.qld.gov.au/",
    "Western Downs": "https://www.wdrc.qld.gov.au/",
    "Wujal Wujal": "https://www.wujalwujalcouncil.qld.gov.au/",
}
# Pages to start from where the home page does not link to the local laws.
SEEDS = {
    "Brisbane": ["https://www.brisbane.qld.gov.au/laws-and-permits/local-laws/council-s-local-laws-database"],
    "Ipswich": [
        "https://www.ipswich.qld.gov.au/About-Council/Media-and-Publications/Corporate-Publications/Local-Laws"
    ],
    "Southern Downs": ["https://www.southerndowns.qld.gov.au/council/council-governance/local-laws"],
    "Toowoomba": ["https://www.tr.qld.gov.au/Business/Business-and-local-laws"],
}
LINK = re.compile(r'<a\b[^>]*href="([^"#]+)"[^>]*>(.*?)</a>', re.I | re.S)
DOC = re.compile(
    r"\.(pdf|docx?)(\?|$|\.aspx)|ArticleDocuments|/-/media/|/media/|/downloads?/file/|/files/assets/|/__data/assets/"
    r"|/documents?/|/download/|dilgpfiles",
    re.I,
)
NAV = re.compile(
    r"local[\s\-_]*laws?|subordinate|laws?[\s\-_]*(and|&|-)?[\s\-_]*polic|council[\s\-_]*documents|publications", re.I
)
LAW = re.compile(r"(subordinate\s+)?local\s+laws?\b|\bS?LL\s?\d|\b(S?LL|by\s?laws?)\b", re.I)
NOT_LAW = re.compile(
    r"application|form\b|fact\s*sheet|guide|notice|policy|brochure|checklist|review|consultation|submission"
    r"|making of|proposed|draft|anti-competitive|public interest test|explanatory|agenda|minutes",
    re.I,
)
REGISTER = re.compile(r"register", re.I)


def councils() -> dict[str, str]:
    """ABS LGA 2021 names to codes for Queensland; Weipa is a town authority, not a local government."""
    wb = openpyxl.load_workbook(ROOT / "data/raw/abs_asgs/LGA_2021_AUST.xlsx", read_only=True)
    rows = wb.active.iter_rows(values_only=True)
    head = list(next(rows))
    i, j, k = (head.index(c) for c in ("LGA_CODE_2021", "LGA_NAME_2021", "STATE_NAME_2021"))
    return {
        r[j].strip(): str(r[i])
        for r in rows
        if r[k] == "Queensland" and not r[j].startswith(("No usual", "Migratory")) and r[j].strip() != "Weipa"
    }


def get(url: str) -> tuple[str, str]:
    r = subprocess.run(["curl", "-sL", "--max-time", "25", "-w", "\n%{http_code}", url], capture_output=True)
    body, _, code = r.stdout.decode("utf-8", "replace").rpartition("\n")
    return code, body


def slugs(name: str) -> list[str]:
    b = re.sub(r"\s*\(qld\)", "", name.lower())
    return list(dict.fromkeys([b.replace(" ", ""), b.replace(" ", "-"), b.split()[0]]))


def links(page: str, base: str):
    for h, t in LINK.findall(page):
        yield up.urljoin(base, html.unescape(h)), " ".join(html.unescape(re.sub("<[^>]+>", " ", t)).split())


def crawl_one(name: str) -> dict:
    homes = [HOMES[name]] if name in HOMES else [f"https://www.{s}.qld.gov.au/" for s in slugs(name)]
    home = body = None
    for h in homes:
        code, b = get(h)
        if code in ("403", "202"):
            return {"council": name, "home": h, "status": f"blocked ({code})", "docs": []}
        if code == "200" and len(b) > 3000:
            home, body = h, b
            break
    if not home:
        return {"council": name, "home": None, "status": "site not found", "docs": []}
    host = up.urlparse(home).netloc.replace("www.", "")
    on_site = lambda u: host in up.urlparse(u).netloc.replace("www.", "")  # noqa: E731
    queue, seen, docs = list(SEEDS.get(name, [])), set(), {}
    for u, t in links(body, home):
        if NAV.search(u + " " + t) and DOC.search(u):
            docs[u] = t
        elif NAV.search(u + " " + t) and on_site(u):
            queue.append(u)
    pages = 0
    while queue and pages < 30:
        u = queue.pop(0)
        if u in seen:
            continue
        seen.add(u)
        code, page = get(u)
        pages += 1
        if code != "200":
            continue
        for v, t in links(page, u):
            if DOC.search(v) and (NAV.search(v + " " + t) or re.search(r"law", t, re.I)):
                docs.setdefault(v, t)
            elif NAV.search(v + " " + t) and on_site(v) and v not in seen and len(seen) < 60:
                queue.append(v)
    return {"council": name, "home": home, "status": f"read ({pages} pages)", "docs": sorted(docs.items())}


def crawl(names: list[str] | None = None) -> None:
    """Crawl every council, or only those named (their rows in crawl.json are replaced)."""
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / "crawl.json"
    old = {r["council"]: r for r in json.loads(path.read_text("utf-8"))} if names and path.exists() else {}
    with cf.ThreadPoolExecutor(10) as ex:
        for r in ex.map(crawl_one, sorted(names or councils())):
            old[r["council"]] = r
    res = [old[n] for n in sorted(old)]
    path.write_text(json.dumps(res, indent=1), "utf-8")
    print(sum(1 for r in res if r["docs"]), "councils with documents of", len(res))


def law_docs(r: dict) -> list[tuple[str, str, str]]:
    """(url, words, role) for the documents that are local laws or registers of them. The words are the link's
    words and the file name, as many links say only "Download" or "Document"."""
    out = []
    for u, t in r["docs"]:
        name = re.sub(r"\.(pdf|docx?)(\.aspx)?$", "", up.unquote(u.split("?")[0].rsplit("/", 1)[-1]), flags=re.I)
        words = f"{t} | {re.sub(r'[-_]+', ' ', name)}"
        if REGISTER.search(words) and LAW.search(words):
            out.append((u, words, "register"))
        elif LAW.search(words) and not NOT_LAW.search(words):
            out.append((u, words, "law"))
    return out


def key(url: str) -> str:
    return "doc-" + hashlib.sha256(url.encode()).hexdigest()[:16]


def fetch_doc(url: str) -> None:
    """Cache one document's text in law_text's format. Plain curl is used: these sites refuse law_text's own
    user-agent string (403) but answer curl's default one, as other council sites did (E-5)."""
    import tempfile
    import time

    path, meta_path = law_text.CACHE / f"{key(url)}.txt", law_text.CACHE / f"{key(url)}.json"
    if path.exists() and meta_path.exists():
        return
    with tempfile.NamedTemporaryFile() as f:
        r = subprocess.run(
            [
                "curl",
                "-sL",
                "--max-time",
                "120",
                "-o",
                f.name,
                "-w",
                "%{http_code} %{url_effective}",
                url.replace(" ", "%20"),
            ],
            capture_output=True,
            text=True,
        )
        code, _, final = r.stdout.partition(" ")
        if code != "200":
            raise RuntimeError(f"HTTP {code}")
        data = Path(f.name).read_bytes()
    if data[:4] == b"%PDF":
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(data)
            f.flush()
            text = subprocess.run(["pdftotext", f.name, "-"], capture_output=True, text=True).stdout
        kind = "pdf"
    elif data[:2] == b"PK":
        text, kind = law_text.docx_text(data), "docx"
    else:
        text, kind = law_text.plain(data.decode("utf-8", "replace")), "html"
    law_text.CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")
    meta = {
        "url": url,
        "final_url": final,
        "kind": kind,
        "retrieved": time.strftime("%Y-%m-%d"),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    meta_path.write_text(json.dumps(meta), "utf-8")


def fetch() -> None:
    res = json.loads((RAW / "crawl.json").read_text("utf-8"))

    def one(r):
        n = 0
        for u, _t, _role in law_docs(r):
            try:
                fetch_doc(u)
                n += 1
            except Exception as e:  # noqa: BLE001 - a failed document is recorded by build, not fatal
                print("failed", r["council"], u, e)
        return n

    with cf.ThreadPoolExecutor(12) as ex:
        print(sum(ex.map(one, res)), "documents cached")


KINDS = [
    ("subordinate", re.compile(r"subordinate|\bSLL", re.I)),
    ("amending", re.compile(r"amend", re.I)),
    ("repealing", re.compile(r"repeal", re.I)),
    ("local law", re.compile(r".")),
]


def title_of(text: str, words: str) -> str:
    """The law's own title from the first lines of its text, else the link words."""
    head = " ".join(text[:1500].split())
    m = re.search(
        r"((?:Subordinate )?Local Law (?:No\.?\s?[\d.]+\s?)?\([^)]{3,90}\)\s?(?:\(No\.?\s?\d+\)\s?)?\d{4})", head
    )
    if m:
        return m.group(1)
    link, _, name = words.partition(" | ")
    w = link if LAW.search(link) or len(link) > 25 else name
    w = re.sub(r"\s*\((PDF|DOCX?)[^)]*\)|\s*PDF\s*•.*$", "", w, flags=re.I)
    return w.strip()


def build() -> None:
    res = json.loads((RAW / "crawl.json").read_text("utf-8"))
    codes = councils()
    rows = []
    for r in res:
        docs = law_docs(r)
        if not docs:
            rows.append(
                dict(
                    council=r["council"],
                    lga=codes[r["council"]],
                    site_status=r["status"],
                    role="",
                    title="",
                    kind="",
                    year="",
                    url="",
                    fetched="",
                    chars="",
                    consolidated="",
                )
            )
            continue
        for u, words, role in docs:
            p = law_text.CACHE / f"{key(u)}.txt"
            text = p.read_text("utf-8") if p.exists() else ""
            ok = bool(text) and not re.search(r"Just a moment|Access denied|Page not found", text[:500], re.I)
            t = title_of(text if ok else "", words)
            kind = next(k for k, rx in KINDS if rx.search(t))
            year = (re.findall(r"(?:19|20)\d\d", t) or [""])[-1]
            rows.append(
                dict(
                    council=r["council"],
                    lga=codes[r["council"]],
                    site_status=r["status"],
                    role=role,
                    title=t[:160],
                    kind=kind if role == "law" else "",
                    year=year,
                    url=u,
                    fetched="yes" if ok else "no",
                    chars=len(text) if ok else 0,
                    consolidated="yes"
                    if re.search(r"consolidat|reprint|as amended", words + text[:3000], re.I)
                    else "",
                )
            )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    laws = [x for x in rows if x["role"] == "law" and x["fetched"] == "yes"]
    print(f"{len(laws)} local-law documents read for {len({x['council'] for x in laws})} of {len(codes)} councils")
    for st in sorted({x["site_status"].split(" (")[0] for x in rows}):
        print(" ", st, len({x["council"] for x in rows if x["site_status"].startswith(st)}))


# ---------------------------------------------------------------- step Q-2: prescribed activities

ACTIVITIES = OUT.parent / "qld_prescribed_activities.csv"
# Model activity names (Local Law No. 1 (Administration), sch 2 pt 1) that bind businesses, with the register family.
# Residents' activities (temporary homes, alterations to council land, keeping animals, cemeteries, parking) are left
# out; works on roads is a state approval (Local Government Act 2009 s 75), so it is not filed per council.
BUSINESS = [
    ("council-street-trading-permit", r"commercial use of local government controlled areas(?: and roads)?"),
    ("council-advertising-sign-approval", r"installation of (?:temporary |moveable )?advertising devices"),
    ("council-temporary-event-approval", r"operation of temporary entertainment events"),
    ("council-caravan-park-approval", r"operation of (?:caravan|tourist|accommodation) parks"),
    ("council-camping-ground-approval", r"operation of camping grounds"),
    ("council-public-pool-approval", r"operation of public swimming pools"),
    ("council-shared-accommodation-approval", r"operation of (?:shared facility|budget|short stay) accommodation"),
    ("council-cane-railway-approval", r"operation of cane railways"),
    (
        "council-loading-zone-permit",
        r"parking in a loading zone by displaying a commercial vehicle identification label",
    ),
    ("council-animal-business-approval", r"operation of a pet shop, cattery or kennel"),
    ("council-ferry-charter-approval", r"operation of a ferry, charter,? or hire service[^.;]{0,90}"),
    ("council-nature-tourism-approval", r"operation of nature[- ]based tourism facilities"),
    ("council-saleyard-approval", r"operation of (?:a )?saleyards?|sale or consignment of stock at a saleyard"),
]
OFFENCE = re.compile(  # capital "A": the clause itself, not a note that paraphrases it
    r"(?-i:A) person must not undertake (?:a|the) prescribed activity without (?:a current|an) approval granted by the"
    r" local government",
    re.I,
)
SECTION = re.compile(r"(\d+)\.?\s+Offence to undertake (?:a )?(?:local law )?prescribed activity", re.I)
LISTS = [
    (
        "sch, pt 1 (prescribed activities)",
        re.compile(r"Part 1\s*[—–-]?\s*Prescribed activities\s+(.{20,2500}?)Part 2", re.I),
    ),
    (  # Boulia, Bundaberg, Somerset: "Schedule 2 Prescribed activities Section 5 Prescribed activities Part 1 ..."
        "sch, pt 1 (prescribed activities)",
        re.compile(r"Prescribed activities\s+Section \d+\s+Prescribed activities\s+Part 1\s+(.{20,2500}?)Part 2", re.I),
    ),
    (
        "sch, item 1 (prescribed activity)",
        re.compile(r"\b1\s+Prescribed activity\s+(.{5,240}?)\s+2\s+Activities", re.I),
    ),
]


def flat(url: str) -> str:
    p = law_text.CACHE / f"{key(url)}.txt"
    return " ".join(p.read_text("utf-8").split()) if p.exists() else ""


def repealed(law: dict, mine: list[dict]) -> bool:
    """Whether a later local law of the council says this Local Law No. 1 is repealed (Moreton Bay's 2023 laws do)."""
    n = re.escape(law["year"])
    rx = re.compile(
        rf"(?<!Subordinate )(?<!Subordinate Local Law and )(?:Council )?Local Law No\.? ?1 \(Administration\) {n}"
        rf"(?:,[^.]{{0,40}})? (?:is|are) repealed|repealed (?:\w+ ){{0,4}}Local Law No\.? ?1 \(Administration\) {n}"
    )
    return any(r["year"] > law["year"] and rx.search(flat(r["url"])) for r in mine)


def activities() -> None:
    """For each council, the business activities its local laws prescribe, with the offence clause and the list."""
    rows = [r for r in csv.DictReader(OUT.open(encoding="utf-8")) if r["role"] == "law" and r["fetched"] == "yes"]
    rows.sort(key=lambda r: (r["consolidated"] == "yes", r["year"]), reverse=True)  # consolidated and newest first
    out = []
    for council in sorted({r["council"] for r in rows}):
        mine = [r for r in rows if r["council"] == council]
        offence = None
        for r in mine:
            t = flat(r["url"])
            m = OFFENCE.search(t)
            if m and r["kind"] == "local law":
                secs = SECTION.findall(t[: m.start()])
                if secs and int(secs[-1]) < 5:  # ss 1-4 are preliminary: a page number sat between "6" and "Offence"
                    two = re.findall(r"(\d+)\s+\d+\s+" + SECTION.pattern.split(r"\s+", 1)[1], t[: m.start()], re.I)
                    secs = two or secs
                # Cherbourg, Kowanyama and Napranum put the offence in s 5(1); the model law has it in s 6(2)
                sub = "1" if re.search(r"\(1\)\s*$", t[max(0, m.start() - 8) : m.start()]) else "2"
                where = (
                    f"s {secs[-1]}({sub})" if secs else "offence for undertaking a prescribed activity without approval"
                )
                offence = (r, m.group(0), where)
                break
        if offence and repealed(offence[0], mine):
            print(f"{council}: {offence[0]['title']} is repealed by a later local law; read the new laws instead")
            continue
        for fam, rx in BUSINESS:
            hit = None
            for r in mine:
                t = flat(r["url"])
                for where, lst in LISTS:
                    for m in lst.finditer(t):
                        a = re.search(rx.replace(" ", r"\s*"), m.group(1), re.I)  # some texts lose spaces
                        if a:
                            sch = re.findall(r"\bSchedule (\d+)\b", t[: m.start()])
                            hit = (r, where.replace("sch,", f"sch {sch[-1]}," if sch else "sch,"), a.group(0))
                            break
                    if hit:
                        break
                if hit:
                    break
            if not hit:
                continue
            r, where, phrase = hit
            out.append(
                dict(
                    council=council,
                    lga=r["lga"],
                    family=fam,
                    activity=phrase,
                    listed_in=r["title"],
                    listed_url=r["url"],
                    listed_where=where,
                    offence_in=offence[0]["title"] if offence else "",
                    offence_url=offence[0]["url"] if offence else "",
                    offence_text=offence[1] if offence else "",
                    offence_locator=offence[2] if offence else "",
                )
            )
    with ACTIVITIES.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(
        f"{len(out)} business activities in {len({x['council'] for x in out})} councils;",
        sum(1 for x in out if x["offence_text"]),
        "with the offence clause read",
    )


COVERAGE = OUT.parent / "qld_council_coverage.csv"
VARIATION = OUT.parent / "qld_council_variation.csv"
HELD = {"Boulia": "the offence clause is split by the page layout"}


def coverage() -> None:
    """One row for each of the 77 councils: what was read and what was filed, so gaps are visible (step Q-2)."""
    laws = list(csv.DictReader(OUT.open(encoding="utf-8")))
    acts = list(csv.DictReader(ACTIVITIES.open(encoding="utf-8")))
    filed: dict[str, list[str]] = {}
    for p in sorted((ROOT / "regulation-register/requirements/local").glob("*/*.json")):
        filed.setdefault(p.parent.name, []).append(json.loads(p.read_text("utf-8"))["family"])
    out = []
    for council, lga in sorted(councils().items()):
        mine = [r for r in laws if r["council"] == council]
        listed = [r for r in mine if r["role"] == "law"]
        image = [r for r in listed if r["fetched"] == "yes" and int(r["chars"] or 0) < 500]
        site = mine[0]["site_status"] if mine else "not crawled"
        reqs = filed.get(lga, [])
        notes = []
        folder = ROOT / "regulation-register/requirements/local" / lga
        docs = [
            any(s["checked"] == "document" for s in json.loads(p.read_text("utf-8"))["sources"])
            for p in folder.glob("*.json")
        ]
        ablis = bool(reqs) and not any(docs)
        if not listed:
            why = (
                "site refuses automated requests"
                if site.startswith("blocked")
                else "site not found"
                if site == "site not found"
                else "no local law linked from the site"
            )
            if reqs:
                status = "requirements filed from ABLIS listings" if ablis else "requirements filed"
                via = f"council site not read ({why}); laws read from the state's database"
                notes.append(f"laws not read: {why}" if ablis else via)
            else:
                status = f"not read: {why}"
        elif reqs and ablis:
            status = "requirements filed from ABLIS listings"
        elif reqs:
            status = "requirements filed"
        else:
            status = "laws listed; no business requirement found"
        if any(docs) and not all(docs):
            notes.append(f"{docs.count(False)} of {len(docs)} requirements quote only an ABLIS listing")
        if image:
            notes.append(f"{len(image)} of {len(listed)} documents are scanned images with no text")
        held = [a for a in acts if a["council"] == council and not a["offence_text"]]
        if held:
            notes.append(f"{len(held)} activities held: {HELD.get(council, 'offence clause not read')}")
        out.append(dict(council=council, lga=lga, site=site, laws_listed=len(listed), activities_read=sum(
            1 for a in acts if a["council"] == council), requirements=len(reqs), families=" ".join(sorted(set(reqs))),
            status=status, notes="; ".join(notes)))
    with COVERAGE.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(collections.Counter(r["status"] for r in out))
    variation(councils())


def variation(names: dict[str, str]) -> None:
    """Councils by family (step Q-5): 'law' where the local law is quoted, 'ABLIS' where only the ABLIS listing is."""
    cells: dict[str, dict[str, str]] = {}
    for p in sorted((ROOT / "regulation-register/requirements/local").glob("*/*.json")):
        d = json.loads(p.read_text("utf-8"))
        if d["jurisdiction"] == "QLD":
            law = any(s["checked"] == "document" for s in d["sources"])
            cells.setdefault(d["lga"], {})[d["family"].removeprefix("council-")] = "law" if law else "ABLIS"
    fams = sorted({f for c in cells.values() for f in c})
    with VARIATION.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["council", "lga", "requirements", *fams])
        for council, lga in sorted(names.items()):
            c = cells.get(lga, {})
            w.writerow([council, lga, len(c), *(c.get(x, "") for x in fams)])
        w.writerow(["councils with the family", "", "", *(sum(1 for c in cells.values() if x in c) for x in fams)])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "crawl":
        crawl(sys.argv[2:] or None)
    else:
        {"fetch": fetch, "build": build, "activities": activities, "coverage": coverage}[cmd]()
