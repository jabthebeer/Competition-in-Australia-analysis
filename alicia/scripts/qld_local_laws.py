"""Step Q-1 of docs/plan_councils_qld.md: list every Queensland council's local laws (DECISIONS E-374).

Usage (in alicia/):
  uv run python scripts/qld_local_laws.py crawl [council ...]  # find local-laws pages and their documents
  uv run python scripts/qld_local_laws.py fetch     # cache each local law's text (law_text.fetch_doc)
  uv run python scripts/qld_local_laws.py build     # write data/processed/legislation/qld_local_laws.csv

Each council's own website is read, starting from its home page and following links whose address or words name
local laws, up to 30 pages for each council. Sites that refuse automated requests are recorded as blocked and are
not worked around (data licensing approach, 2 December 2026); so are the state's local laws database pages and the
Government Gazette PDFs. Crawl results go in data/raw/qld_local_laws/crawl.json and the texts in data/raw/law_text/
(neither committed). Only metadata and short titles are written to the CSV.
"""

from __future__ import annotations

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


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "crawl":
        crawl(sys.argv[2:] or None)
    else:
        {"fetch": fetch, "build": build}[cmd]()
