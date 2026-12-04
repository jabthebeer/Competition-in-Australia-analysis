"""Build regulatory maps for register regimes beyond the National Construction Code (DECISIONS E-601).

A regime in ``regulation-register/regimes/`` is a body of regulation a business deals with as one task. Its map shows
the regime, the principal laws in each jurisdiction that the register cites for it, the instruments made under each
principal law (regulations, rules, codes of practice, modern awards), and the register requirements each law
imposes. Each map is written to ``data/processed/<regime>/regulatory_map.json`` in the shape set out in
``docs/plan_ncc_ingestion.md``, section 7, so the regulatory map page reads it with no change to the data path.

Where the parts come from:

- principal laws: the instruments of the register records the regime lists (role ``principal`` or any Act), and the
  Acts its register requirements cite;
- instruments under a principal law: the register's own citations (requirements citing a regulation or an award, and
  records' ``regulation``, ``code`` and ``other`` instruments), plus every in-force instrument in the jurisdiction's
  catalogue (``data/processed/legislation/<state>_catalogue.csv``) whose name starts with the Act's name and then
  names an instrument (for example "Work Health and Safety (Mines) Regulation 2022" under the Work Health and Safety
  Act 2011). Amending, repealing and commencement instruments are left out;
- the basis of each "made under" link: for the Commonwealth, NSW, Queensland, WA, SA and Tasmania, the instrument's
  own words naming the Act it is made under, read from the Open Australian Legal Corpus (``data/raw/oalc/``, fetched
  by ``scripts/fetch_oalc.py``; not committed). A catalogue match whose text is in the corpus but never names the Act
  is dropped. Victorian, ACT and NT instruments are not in the corpus, so their links rest on the name match alone
  (``matched: "title"``) and carry no quote. Modern awards are linked to the Fair Work Act 2009, Part 2-3, the Part
  under which the Fair Work Commission makes them;
- requirements: the register requirements whose ``regime`` is the regime, each linked from the most specific law it
  cites, with its provisions as the locator.

Quotes are at most 300 characters and are never taken from Victorian or ACT legislation (data licensing review of
28 November 2026, approved by the owner on 2 December 2026: own-words summaries and short attributed quotes; those
two registers reserve their rights).

Usage (from alicia/):
    uv run python scripts/fetch_oalc.py      # once, to fill data/raw/oalc/ (about 3 minutes)
    uv run python scripts/regime_maps.py     # build the maps in MAPS
"""

from __future__ import annotations

import csv
import datetime as dt
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REG = ROOT / "regulation-register"
LEG = ROOT / "data" / "processed" / "legislation"
OALC = ROOT / "data" / "raw" / "oalc"
OUT = ROOT / "data" / "processed"

# The regimes mapped, chosen for the depth of their principal-law to instrument structure in the register and the
# catalogues (DECISIONS E-601). Each is mapped to the folder its map is written to.
MAPS = {
    "work-health-and-safety": "Model laws adopted by each jurisdiction except Victoria, with each state's regulations "
    "and codes of practice under its Act.",
    "employment-law": "The Fair Work Act 2009 with its regulations and the modern awards made under it, beside the "
    "state laws (long service leave, workplace surveillance) the register cites.",
    "energy-markets": "The national energy laws, applied in each participating state by its own application Act, with "
    "each state's regulations and the retail and pricing laws the register cites.",
    "health-practitioners-and-facilities": "The Health Practitioner Regulation National Law, adopted or applied by "
    "each state and territory, with the regulations and facility licensing laws under it.",
    "financial-services": "The Commonwealth's financial services, credit and payments laws, with the regulations, "
    "rules and instruments made under them.",
    # Second batch (DECISIONS E-602): areas where each state has its own law.
    "building-licensing-and-approvals": "Each state's building, building practitioner and home building laws, with "
    "the regulations under them; the National Construction Code has its own map.",
    "environment-protection": "Each jurisdiction's environment protection laws, with the regulations and other "
    "instruments made under them.",
    "biosecurity": "The Commonwealth's biosecurity law and each state's biosecurity or plant and animal health laws, "
    "with the instruments made under them.",
    "therapeutic-goods-and-poisons": "The Commonwealth's therapeutic goods law and each state's medicines and poisons "
    "laws, with the instruments made under them.",
    "tobacco-and-vapes": "Each state's tobacco and vaping retail laws and the Commonwealth's tobacco and vaping laws, "
    "with the instruments made under them.",
    "fisheries": "Each jurisdiction's fisheries and aquaculture laws, with the regulations, rules and notices made "
    "under them.",
}

# Principal laws whose instruments belong to another map: they stay on this map, linked across, but their
# catalogue instruments are listed only on their own map.
EXPAND_ELSEWHERE = {
    "tobacco-and-vapes": {("CTH", "Therapeutic Goods Act 1989")},  # on the therapeutic goods map
}

QUOTE_MAX = 300
NO_QUOTE = {"VIC", "ACT"}  # registers that reserve their rights (data licensing review, 28 November 2026)
CORPUS = {
    "CTH": "commonwealth",
    "NSW": "new_south_wales",
    "QLD": "queensland",
    "WA": "western_australia",
    "SA": "south_australia",
    "TAS": "tasmania",
}
SUFFIX = re.compile(r"\s*\((?:Cth|Cwlth|NSW|Vic|Qld|WA|SA|Tas|ACT|NT|\d{4}-\d+)\)$")
INSTRUMENT_WORD = re.compile(
    r"^(?:\(|Regulations?\b|Rules?\b|Codes?\b|Orders?\b|Determinations?\b|By-?laws?\b|Notices?\b|Declarations?\b|"
    r"Instruments?\b|Standards?\b|Proclamations?\b|Directions?\b|Guidelines?\b|Specifications?\b|Exemptions?\b)"
)
SKIP = re.compile(r"\b(?:Amendment|Amending|Repeal|Commencement|Revocation|Consequential|Validation)\b", re.I)
AWARD_BASIS = {
    "source": "Fair Work Act 2009 (Cth)",
    "locator": "Part 2-3 (modern awards), under which the Fair Work Commission makes modern awards",
    "url": "https://www.legislation.gov.au/C2009A00028/latest/text",
}


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:80]


def clean(title: str) -> str:
    """A law's title without a jurisdiction or number suffix: "Home Building Act 1989 (NSW)" and "Design and Building
    Practitioners Act 2020 No 7" become the bare title."""
    t = SUFFIX.sub("", (title or "").strip())
    return re.sub(r"(\bAct \d{4}) No\.? \d+$", r"\1", t)


def stem(title: str) -> str | None:
    m = re.match(r"^(.+?) Act(?: \d{4})?(?: \(No\. \d+\))?$", clean(title))
    return m.group(1) if m and len(m.group(1)) >= 6 else None


def is_instrument(title: str) -> bool:
    """A regulation, rule, order or similar, by its name (some records list one as a principal instrument)."""
    t = clean(title)
    return bool(re.search(r"\b(Regulations?|Rules?|Orders?|By-?laws?|Determinations?|Notices?)\b( \d{4})?$", t))


def short_quote(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= QUOTE_MAX else text[: QUOTE_MAX - 1].rsplit(" ", 1)[0] + "…"


def load(path: Path):
    return json.loads(path.read_text("utf-8"))


def catalogues() -> dict[str, list[dict]]:
    out = {}
    for f in sorted(LEG.glob("*_catalogue.csv")):
        j = f.name.split("_")[0].upper()
        with f.open(encoding="utf-8") as fh:
            out[j] = list(csv.DictReader(fh))
    return out


def cat_url(j: str, row: dict) -> str:
    if row.get("url"):
        return row["url"]
    if j == "CTH":
        return f"https://www.legislation.gov.au/{row['register_id']}/latest/text"
    return ""


class Corpus:
    """Instrument texts from the Open Australian Legal Corpus, looked up by official URL or register id."""

    def __init__(self) -> None:
        self.by_key: dict[str, str] = {}
        self.as_at = None
        for f in sorted(OALC.glob("*.jsonl.gz")):
            with gzip.open(f, "rt", encoding="utf-8") as fh:
                for line in fh:
                    d = json.loads(line)
                    if d.get("type") != "secondary_legislation":
                        continue
                    text = d.get("text") or ""
                    for k in self.keys(d.get("url", ""), d.get("version_id", "")):
                        self.by_key.setdefault(k, text)

    @staticmethod
    def keys(url: str, version_id: str = "") -> list[str]:
        ks = []
        if url:
            u = url.rstrip("/")
            ks.append(u.lower())
            ks.append(u.split("/")[-1].lower())
            m = re.search(r"/(F\d{4}[A-Z]\d+|C\d{4}[A-Z]\d+)", u)
            if m:
                ks.append(m.group(1).lower())
            m = re.search(r"(sl-\d{4}-\d+|sr-\d{4}-\d+)", u)
            if m:
                ks.append(m.group(1).lower())
        if version_id:
            ks.append(version_id.split("/")[-1].lower())
        return ks

    def text(self, j: str, register_id: str, url: str) -> str | None:
        if j not in CORPUS:
            return None
        for k in [register_id.lower(), *self.keys(url)]:
            if k in self.by_key:
                return self.by_key[k]
        return None


def made_under_quote(text: str, act_title: str) -> str | None:
    """The instrument's own words tying it to the Act: "made under ... <Act>" or "under section ... of the <Act>"
    (no more than 80 characters apart, with no other Act named between), or a definition "Act means the <Act>"."""
    name = clean(act_title)
    flat = re.sub(r"\s+", " ", text)
    m = re.search(r"\b(?:[Tt]he )?Act means (?:the )?" + re.escape(name), flat)
    if m:
        return short_quote(m.group(0))
    kw = re.compile(
        r"\b(?:made under|under (?:sub)?sections?|under (?:sub)?regulation|under the|pursuant to|"
        r"powers? conferred (?:on \w+ )?by)\b",
        re.I,
    )
    for m in re.finditer(re.escape(name), flat[:60000]):
        before = flat[max(0, m.start() - 80) : m.start()]
        kws = list(kw.finditer(before))
        if not kws or re.search(r"\bAct\b", before[kws[-1].end() :]):
            continue
        # Up to eight words before the keyword, within its sentence, then the keyword through to the Act's name.
        lead = flat[max(0, m.start() - 80 + kws[-1].start() - 120) : m.start() - 80 + kws[-1].start()]
        lead = re.split(r"(?<=[.;:])\s", lead)[-1].split(" ")[-9:]
        quote = (" ".join(w for w in lead if w) + " " + before[kws[-1].start() :] + name).strip()
        return short_quote(quote)
    return None


class Builder:
    def __init__(self, regime: dict, cats: dict, corpus: Corpus, records: dict, reqs: list[dict]) -> None:
        self.g = regime
        self.cats = cats
        self.corpus = corpus
        self.records = records
        self.reqs = [q for q in reqs if q.get("regime") == regime["id"]]
        self.nodes: dict[str, dict] = {}
        self.links: list[dict] = []
        self.seen_links: set[tuple] = set()
        self.root = f"regime-{regime['id']}"

    # Nodes and links -------------------------------------------------------------------------------------------
    def node(self, nid: str, **kw) -> str:
        if nid not in self.nodes:
            self.nodes[nid] = {"id": nid, **{k: v for k, v in kw.items() if v not in (None, "", [])}}
        else:
            n = self.nodes[nid]
            for k, v in kw.items():
                if v not in (None, "", []) and k not in n:
                    n[k] = v
                if k == "register_records" and v:
                    n["register_records"] = sorted(set(n.get("register_records", [])) | set(v))
        return nid

    def link(self, source: str, target: str, relation: str, jurisdiction: str, basis: dict | None = None, **kw) -> None:
        key = (source, target, relation)
        if key in self.seen_links or source == target:
            return
        self.seen_links.add(key)
        lk = {"source": source, "target": target, "relation": relation, "jurisdiction": jurisdiction}
        lk.update({k: v for k, v in kw.items() if v not in (None, "")})
        if basis:
            lk["basis"] = {k: v for k, v in basis.items() if v not in (None, "")}
        self.links.append(lk)

    def law_id(self, j: str, title: str, register_id: str | None) -> str:
        return f"law-{j.lower()}-{slug(clean(title))}"

    def law(self, j: str, title: str, register_id: str | None, url: str | None, kind: str, rec: str | None = None):
        if kind == "act" and is_instrument(title):
            kind = "sub"
        ntype = "principal-law" if kind == "act" else ("award" if kind == "award" else "instrument")
        nid = self.law_id(j, title, register_id)
        if nid in self.nodes and self.nodes[nid]["type"] == "instrument" and ntype == "principal-law":
            self.nodes[nid]["type"] = ntype
        return self.node(
            nid,
            type=ntype,
            label=clean(title),
            jurisdiction=j,
            register_id=register_id,
            url=url,
            register_records=[rec] if rec else None,
        )

    # Build ------------------------------------------------------------------------------------------------------
    def build(self) -> dict:
        g = self.g
        self.node(
            self.root,
            type="regime",
            label=g["name"],
            jurisdiction="national",
            what=g.get("what"),
            consistency=g.get("consistency_note") or g.get("consistency"),
            source=self.regime_source(),
        )
        principals: dict[str, list[str]] = {}

        def add_principal(j, title, rid, url, rec=None, basis=None):
            nid = self.law(j, title, rid, url, "act", rec)
            principals.setdefault(j, [])
            if nid not in principals[j]:
                principals[j].append(nid)
            self.link(self.root, nid, "principal-law", j, basis)
            return nid

        # 1. Register records: their principal laws and the instruments under them.
        for rid in g.get("records", []):
            r = self.records.get(rid)
            if not r:
                continue
            j = r["jurisdiction"]
            ins = r.get("instruments") or []
            mains = []
            for i in ins:
                title = i.get("title") or ""
                is_act = bool(re.search(r"\bAct\b", clean(title))) and not is_instrument(title)
                if is_instrument(title) and i.get("role") != "amending":
                    continue
                if i.get("role") == "principal" or (is_act and i.get("role") not in ("amending",)):
                    mains.append(
                        add_principal(
                            j,
                            title,
                            i.get("register_id"),
                            i.get("register_url"),
                            rid,
                            {"source": "ALICIA register", "locator": f"Register item {rid}"},
                        )
                    )
            for i in ins:
                role = i.get("role")
                title = i.get("title") or ""
                if (role in ("regulation", "code", "other") and not re.search(r"\bAct\b", clean(title))) or (
                    is_instrument(title) and role != "amending"
                ):
                    sid = self.law(j, i.get("title") or "", i.get("register_id"), i.get("register_url"), "sub", rid)
                    parent = self.parent_for(j, i.get("title") or "", mains or principals.get(j, []))
                    if parent:
                        self.made_under(
                            parent,
                            sid,
                            j,
                            i.get("register_id") or "",
                            i.get("register_url") or "",
                            fallback={"source": "ALICIA register", "locator": f"Register item {rid} lists both"},
                            relation_if_unverified="cited-with",
                        )
                    else:
                        self.link(
                            self.root,
                            sid,
                            "covers",
                            j,
                            {"source": "ALICIA register", "locator": f"Register item {rid}"},
                        )
                elif role == "amending" and mains:
                    aid = self.node(
                        self.law_id(j, i.get("title") or "", i.get("register_id")),
                        type="amending-law",
                        label=clean(i.get("title") or ""),
                        jurisdiction=j,
                        register_id=i.get("register_id"),
                        url=i.get("register_url"),
                        register_records=[rid],
                    )
                    self.link(
                        mains[0], aid, "amended-by", j, {"source": "ALICIA register", "locator": f"Register item {rid}"}
                    )

        # 2. Register requirements: the Acts they cite are principal laws; instruments and awards sit under them.
        for q in sorted(self.reqs, key=lambda q: q["id"]):
            j = q["jurisdiction"]
            acts, subs = [], []
            for law in q.get("laws") or []:
                lj = law.get("jurisdiction") or j
                if law.get("kind") == "act":
                    acts.append(
                        add_principal(
                            lj,
                            law["title"],
                            law.get("register_id"),
                            law.get("register_url"),
                            q["id"],
                            {"source": "ALICIA register", "locator": f"Requirement {q['id']}"},
                        )
                    )
                else:
                    award = bool(re.match(r"^MA\d{6}$", law.get("register_id") or ""))
                    subs.append(
                        (
                            lj,
                            law,
                            self.law(
                                lj,
                                law["title"],
                                law.get("register_id"),
                                law.get("register_url"),
                                "award" if award else "sub",
                                q["id"],
                            ),
                            award,
                        )
                    )
            for lj, law, sid, award in subs:
                if award:
                    fw = next((a for a in acts if self.nodes[a]["label"].startswith("Fair Work Act 2009")), None)
                    if fw:
                        self.link(fw, sid, "made-under", lj, AWARD_BASIS)
                        continue
                parent = self.parent_for(
                    lj, law["title"], [a for a in acts if self.nodes[a]["jurisdiction"] == lj] or principals.get(lj, [])
                )
                if parent:
                    self.made_under(
                        parent,
                        sid,
                        lj,
                        law.get("register_id") or "",
                        law.get("register_url") or "",
                        fallback={"source": "ALICIA register", "locator": f"Requirement {q['id']} cites both laws"},
                        relation_if_unverified="cited-with",
                    )
                else:
                    self.link(
                        self.root, sid, "covers", lj, {"source": "ALICIA register", "locator": f"Requirement {q['id']}"}
                    )
            self.requirement(q, [s for _, _, s, _ in subs] or acts)

        # 3. Instruments first met before their Act was known: move them under it, and drop the regime link when
        # the instrument already sits under a law.
        has_parent = {lk["target"] for lk in self.links if lk["source"] != self.root}
        original, self.links, self.seen_links, moves = self.links, [], set(), []
        for lk in original:
            n = self.nodes[lk["target"]]
            if lk["source"] == self.root and n["type"] != "principal-law":
                if lk["target"] in has_parent:
                    continue
                parent = self.parent_for(n["jurisdiction"], n["label"], principals.get(n["jurisdiction"], []))
                if parent:
                    moves.append((parent, n, lk.get("basis")))
                    continue
            self.links.append(lk)
            self.seen_links.add((lk["source"], lk["target"], lk["relation"]))
        for parent, n, basis in moves:
            self.made_under(
                parent,
                n["id"],
                n["jurisdiction"],
                n.get("register_id") or "",
                n.get("url") or "",
                fallback=basis,
                relation_if_unverified="cited-with",
            )

        # 4. Catalogue instruments under each principal Act.
        for j, ids in principals.items():
            for pid in ids:
                self.catalogue_children(j, pid)

        nodes = list(self.nodes.values())
        types = sorted({n["type"] for n in nodes})
        rels = sorted({lk["relation"] for lk in self.links})
        return {
            "note": self.note(),
            "built_on": dt.date.today().isoformat(),
            "node_types": types,
            "relations": rels,
            "nodes": nodes,
            "links": self.links,
        }

    def regime_source(self) -> dict:
        """The map's main outside source: the corpus the instruments' wording is read from."""
        return {
            "publisher": "Open Australian Legal Corpus v7.1.0 (Isaacus)",
            "url": "https://huggingface.co/datasets/isaacus/open-australian-legal-corpus",
            "licence": "CC BY 4.0",
            "as_at": "2025-03-10",
        }

    def parent_for(self, j: str, title: str, candidates: list[str]) -> str | None:
        """The principal law an instrument sits under: the candidate whose name its name starts with, else the only
        candidate, else none."""
        name = clean(title)
        for c in sorted(candidates, key=lambda c: -len(self.nodes[c]["label"])):
            s = stem(self.nodes[c]["label"])
            if s and name.startswith(s + " ") and INSTRUMENT_WORD.match(name[len(s) + 1 :]):
                return c
        same = [c for c in candidates if self.nodes[c]["jurisdiction"] == j]
        return same[0] if len(same) == 1 else None

    def made_under(
        self,
        parent: str,
        child: str,
        j: str,
        register_id: str,
        url: str,
        fallback: dict | None = None,
        relation_if_unverified: str = "made-under",
    ) -> bool:
        text = self.corpus.text(j, register_id, url)
        act = self.nodes[parent]
        q = made_under_quote(text, act["label"]) if text else None
        if q:
            basis = {
                "source": f"{self.nodes[child]['label']} ({j})",
                "url": url or None,
                "locator": "The instrument's opening provisions (Open Australian Legal Corpus v7.1.0)",
            }
            if j not in NO_QUOTE:
                basis["quote"] = q
            self.link(parent, child, "made-under", j, basis)
            self.nodes[child].setdefault("matched", "text")
            return True
        self.link(parent, child, relation_if_unverified, j, fallback)
        self.nodes[child].setdefault("matched", "register")
        return False

    def catalogue_children(self, j: str, pid: str) -> None:
        act = self.nodes[pid]
        s = stem(act["label"])
        if not s or (j, act["label"]) in EXPAND_ELSEWHERE.get(self.g["id"], set()):
            return
        for row in self.cats.get(j, []):
            if row.get("collection") == "Act":
                continue
            name = clean(row["name"])
            if not name.startswith(s + " ") or not INSTRUMENT_WORD.match(name[len(s) + 1 :]) or SKIP.search(name):
                continue
            url = cat_url(j, row)
            text = self.corpus.text(j, row["register_id"], url)
            if j in CORPUS and text is None:
                continue  # not in force at the corpus date, or not matched: leave out rather than guess
            q = made_under_quote(text, act["label"]) if text else None
            if text is not None and not q:
                continue  # its text never says it is made under this Act
            ntype = "code-of-practice" if re.search(r"\bCodes? of Practice\b", name, re.I) else "instrument"
            nid = self.law_id(j, name, row["register_id"])
            existing = nid in self.nodes
            self.node(
                nid,
                type=ntype,
                label=name,
                jurisdiction=j,
                register_id=row["register_id"],
                url=url,
                matched="text" if q else "title",
            )
            if existing and self.nodes[nid]["type"] == "instrument" and ntype == "code-of-practice":
                self.nodes[nid]["type"] = ntype
            if q:
                basis = {
                    "source": f"{name} ({j})",
                    "url": url,
                    "locator": "The instrument's opening provisions (Open Australian Legal Corpus v7.1.0)",
                }
                if j not in NO_QUOTE:
                    basis["quote"] = q
            else:
                basis = {
                    "source": f"{j} legislation catalogue",
                    "locator": "Matched by name only: the instrument's "
                    "text is not in the corpus, so the Act it is made under was not read",
                }
            self.link(pid, nid, "made-under", j, basis)

    def requirement(self, q: dict, parents: list[str]) -> None:
        j = q["jurisdiction"]
        rid = self.node(
            f"req-{q['id']}",
            type="requirement",
            label=q["title"],
            jurisdiction=j,
            register_records=[q["id"]],
            kind=q.get("kind"),
        )
        src = next((s for s in q.get("sources") or [] if s.get("quote")), None)
        laws = q.get("laws") or []
        for p in parents[:2]:
            law = next(
                (x for x in laws if self.law_id(x.get("jurisdiction") or j, x["title"], x.get("register_id")) == p), {}
            )
            pj = self.nodes[p]["jurisdiction"]
            basis = {"source": self.nodes[p]["label"], "locator": law.get("provisions")}
            if src and pj not in NO_QUOTE and j not in NO_QUOTE and src.get("url") == law.get("register_url"):
                basis["quote"] = short_quote(src["quote"])
                basis["locator"] = src.get("locator") or basis["locator"]
            self.link(p, rid, "imposes", j, basis)

    def note(self) -> str:
        return (
            f"Regulatory map for {self.g['name'].lower()} (beta). {MAPS.get(self.g['id'], '')} Nodes are the regime, "
            "the principal laws the ALICIA register cites for it in each jurisdiction, the instruments made under "
            "them (regulations, rules, codes of practice and modern awards) and the register requirements they "
            "impose; links run from parent to child and are typed. Built by alicia/scripts/regime_maps.py from the "
            "register, the state and Commonwealth legislation catalogues and the Open Australian Legal Corpus "
            "(v7.1.0, CC BY 4.0; legislation sourced from each register at 10 March 2025). Victorian, ACT and NT "
            "instruments are matched by name only. Methods: docs/regime_maps.md."
        )


def main(argv: list[str]) -> None:
    wanted = argv or list(MAPS)
    if not OALC.exists() or not any(OALC.glob("*.jsonl.gz")):
        sys.exit("data/raw/oalc/ is empty: run scripts/fetch_oalc.py first")
    records = {}
    for f in sorted((REG / "records").glob("*.json")):
        r = load(f)
        records[r["id"]] = r
    reqs = [load(f) for f in sorted((REG / "requirements").glob("*/*.json"))]
    cats = catalogues()
    corpus = Corpus()
    print(f"corpus: {len(corpus.by_key):,} keys")
    for rid in wanted:
        g = load(REG / "regimes" / f"{rid}.json")
        data = Builder(g, cats, corpus, records, reqs).build()
        out = OUT / rid / "regulatory_map.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists():  # keep the build date when nothing else has changed, so a rebuild leaves no diff
            old = load(out)
            if {**old, "built_on": data["built_on"]} == data:
                data["built_on"] = old["built_on"]
        out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", "utf-8")
        by = {}
        for n in data["nodes"]:
            by[n["type"]] = by.get(n["type"], 0) + 1
        print(f"{rid}: {len(data['nodes'])} nodes, {len(data['links'])} links, {by}")


if __name__ == "__main__":
    main(sys.argv[1:])
