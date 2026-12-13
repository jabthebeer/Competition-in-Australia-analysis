"""Screen the register and the legislation catalogues for overlap: rules repeated across the states, and rules the
Commonwealth and the states both make (DECISIONS E-604).

The owner asked (4 December 2026) for more of the register's data to be used to find where regulation overlaps, before
the regulatory map tags it. This script gathers every signal of overlap the register and the catalogues already hold,
one row per signal, and ranks the register's regimes by them. It reads; it does not change the register.

Signals (the ``signal`` column):

- ``same-requirement``: the same requirement (a register requirement family) is drafted for 2 or more
  jurisdictions. The jurisdictions the gap log says do not have it are listed, since a requirement held by some
  states and not others is a variation, not only a repeat. An existing setting (a register item) of the same family
  counts its jurisdiction in, where the setting puts no duty on business to draft (a lottery run by a State body);
- ``same-setting``: existing settings or barriers (register items) of one family in 2 or more jurisdictions, where
  no requirement family matches (water price regulation, casino licence caps, payroll tax). Added for the levers
  items, DECISIONS E-406;
- ``same-law-name``: an Act or regulation of the same name is in force in 2 or more jurisdictions' catalogues, and at
  least one of them is business-relevant (a register requirement cites it, or its screening found a business duty).
  Where the corpus holds the text of 2 or more of them, the text is compared: ``near copy`` (half or more of the
  7-word passages are shared, on average, between pairs), ``partly shared`` (15% to 50%) or ``own text`` (less);
  Acts that refer a power to the Commonwealth are marked ``referral``, since they remove a state law rather than
  repeat one;
- ``both-tiers-same-function``: a regime's layers say a Commonwealth body and a state body both do the same thing
  (license, approve, inspect or set rules);
- ``shared-administration``: a requirement whose same function is done by both a Commonwealth body and a state body;
- ``register-issue``: the regime's issues, as sourced in the register, tag it duplicative, Commonwealth-state
  overlap or multi-agency;
- ``cth-state-pair``: a Commonwealth requirement and state requirements of the same kind in the same regime. These
  are candidates, not findings. Each pair takes its verdict from regulation-register/overlap-reviews.json (overlap,
  partial overlap, split by coverage or different activity); a pair not reviewed yet is marked ``split by coverage``
  where the Commonwealth requirement's own words limit it to Commonwealth waters, places or workers, exports or
  imports, and ``check`` otherwise;
- ``source-says-duplication``: a register record, recommendation or evaluation whose own sourced text describes
  duplication or overlap.

Writes to data/processed/overlap/:
- overlap_signals.csv: one row per signal, with the register requirements (and items) and the laws (each with its id
  in its official register) behind it;
- overlap_laws.csv: one row per signal and law: the specific legislation each signal rests on, by jurisdiction and
  register id, with the requirements that cite it. Signals about a whole regime (its layers or issues) name no law;
- same_name_laws.csv: each law name in force in 2 or more jurisdictions, with the text comparison and whether it is
  business-relevant (only those become signals);
- regime_overlap.csv: for each regime, the count of each signal and of the laws they name (overlap_laws.csv lists
  them), ranked by the signals that span the Commonwealth and a state (counting the candidate pairs only where the
  review found overlap), then by all signals;
- overlap.json: the same, keyed for the regulatory map page.

The text comparison needs the Open Australian Legal Corpus in data/raw/oalc/ (scripts/fetch_oalc.py; not committed).
Without it, the comparison columns keep their last values if same_name_laws.csv exists, else are left blank.

Usage (from alicia/): uv run python scripts/overlap_screen.py
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import statistics
import zlib
from collections import Counter, defaultdict
from pathlib import Path

from alicia.menu.regmap import law_stem
from alicia.register.families import load_families

ROOT = Path(__file__).resolve().parents[2]
REG = ROOT / "regulation-register"
LEG = ROOT / "data" / "processed" / "legislation"
OALC = ROOT / "data" / "raw" / "oalc"
OUT = ROOT / "data" / "processed" / "overlap"
STATES = ("NSW", "VIC", "QLD", "WA", "SA", "TAS", "ACT", "NT")
JUR = ("CTH", *STATES)
CORPUS = {
    "commonwealth": "CTH",
    "new_south_wales": "NSW",
    "queensland": "QLD",
    "south_australia": "SA",
    "tasmania": "TAS",
    "western_australia": "WA",
}
# Titles that change or end another law, or are made for one occasion, are not a body of rules of their own.
SKIP = re.compile(
    r"Amendment|Repeal|Appropriation|Validation|Transitional|Commencement|Proclamation|Revocation|Consequential|"
    r"Savings|\bOrder\b|\bNotice\b",
    re.I,
)
REFERRAL = re.compile(
    r"\(Commonwealth Powers\)|Commonwealth Powers \(|\(Request\)|Cross-vesting|State Jurisdiction", re.I
)
# Words in a Commonwealth requirement that confine it to ground the states do not regulate.
SPLIT = re.compile(
    r"offshore|commonwealth waters|commonwealth places|commonwealth land|seacare|torres strait|antarctic|"
    r"\bexport|\bimport|interstate|international|chemical weapons|nuclear|commonwealth (employees|workers|employer)",
    re.I,
)
NEAR, PART = 0.5, 0.15
OVERLAP = re.compile(r"(partial )?overlap:")
VERB = {
    "licenses": "license",
    "approves": "approve",
    "inspects": "inspect",
    "sets-rules": "set the rules",
    "enforces": "enforce",
}
ISSUE = {
    "duplicative": "Duplicative",
    "cth-state-overlap": "Commonwealth and state overlap",
    "multi-agency": "Several agencies",
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def requirements() -> list[dict]:
    out = []
    for f in sorted((REG / "requirements").glob("*/*.json")):
        q = load_json(f)
        if q.get("tier") in ("state", "cth"):
            out.append(q)
    return out


def settings() -> dict[str, list[dict]]:
    """Existing settings and barriers (register items) that share a family, by family, in jurisdiction order."""
    out: dict[str, list[dict]] = defaultdict(list)
    for f in sorted((REG / "records").glob("*.json")):
        r = load_json(f)
        if r.get("kind") in ("setting", "barrier") and r.get("family") and r.get("jurisdiction") in JUR:
            out[r["family"]].append(r)
    for rs in out.values():
        rs.sort(key=lambda r: (JUR.index(r["jurisdiction"]), r["id"]))
    return dict(out)


def rec_laws(r: dict) -> list[tuple[str, str, str, str]]:
    """The laws a register item names, with each law's id in its official register."""
    return [
        (r["jurisdiction"], x.get("register_id") or "", x.get("title") or "", x.get("register_url") or "")
        for x in r.get("instruments") or []
        if isinstance(x, dict) and x.get("title")
    ]


def catalogue_laws() -> dict[str, dict[str, dict]]:
    """Each law name and, for each jurisdiction whose catalogue lists it, the listing's name, register id and screening
    call. A Commonwealth instrument is kept only where a state law has the same name: the Commonwealth catalogue lists
    about 24,000, nearly all of them notices and determinations with no state counterpart."""
    out: dict[str, dict[str, dict]] = defaultdict(dict)
    cth_inst: dict[str, dict] = {}
    for f in sorted(LEG.glob("*_catalogue.csv")):
        j = f.stem.split("_")[0].upper()
        if j not in JUR:
            continue
        with f.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                name = r.get("name") or ""
                if not name or SKIP.search(name):
                    continue
                rid = r.get("register_id", "")
                url = r.get("url") or (
                    f"https://www.legislation.gov.au/{rid}/latest/text" if j == "CTH" and rid else ""
                )
                entry = {
                    "name": name,
                    "id": rid,
                    "url": url,
                    "call": r.get("call", ""),
                    "reqs": r.get("requirements", ""),
                }
                if j == "CTH" and r.get("collection") != "Act":
                    cth_inst.setdefault(law_stem(name), entry)
                    continue
                if re.search(r"\((Cwlth|Cth)\)\s*$", name) and j != "CTH":
                    continue  # a Commonwealth Act listed by a territory
                out[law_stem(name)].setdefault(j, entry)
    for s, entry in cth_inst.items():  # a Commonwealth instrument counts only where a state has one of that name
        if s in out:
            out[s].setdefault("CTH", entry)
    return out


def shingles(text: str) -> set[int]:
    """A quarter sample (by hash) of the text's 7-word passages, so two texts' shared share can be estimated."""
    w = re.findall(r"[a-z]+", text.lower())
    out = set()
    for i in range(len(w) - 6):
        h = zlib.crc32(" ".join(w[i : i + 7]).encode())
        if h % 4 == 0:
            out.add(h)
    return out


def compare_texts(stems: set[str]) -> dict[str, dict]:
    """For each stem, the text of the longest version in each corpus jurisdiction, compared pair by pair."""
    texts: dict[str, dict[str, set[int]]] = defaultdict(dict)
    size: dict[tuple[str, str], int] = {}
    for f, j in CORPUS.items():
        path = OALC / f"{f}.jsonl.gz"
        if not path.exists():
            return {}
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            for line in fh:
                d = json.loads(line)
                if d.get("type") not in ("primary_legislation", "secondary_legislation"):
                    continue
                c = d.get("citation") or ""
                s = law_stem(c)
                if s not in stems or SKIP.search(c):
                    continue
                n = len(d.get("text") or "")
                if size.get((s, j), -1) >= n:
                    continue
                size[(s, j)] = n
                texts[s][j] = shingles(d["text"])
    out = {}
    for s, by in texts.items():
        js = sorted(by)
        pairs = []
        for a in range(len(js)):
            for b in range(a + 1, len(js)):
                A, B = by[js[a]], by[js[b]]
                if A and B:
                    pairs.append((js[a], js[b], len(A & B) / len(A | B)))
        if pairs:
            m = statistics.median(p[2] for p in pairs)
            out[s] = {
                "compared": ",".join(js),
                "shared_median": round(m, 3),
                "text": "near copy" if m >= NEAR else "partly shared" if m >= PART else "own text",
                "pairs": "; ".join(f"{a}-{b} {x:.2f}" for a, b, x in pairs),
            }
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    reqs = requirements()
    regimes = {f.stem: load_json(f) for f in sorted((REG / "regimes").glob("*.json"))}
    gaps = load_json(REG / "requirement-gaps.json")["gaps"]
    signals: list[dict] = []
    law_rows: list[dict] = []

    cat = catalogue_laws()

    def q_laws(q) -> list[tuple[str, str, str, str]]:
        """The laws a requirement cites, with each law's id in its official register; where the requirement gives no
        id, the id of the law of that name in the jurisdiction's catalogue."""
        out = []
        for law in q.get("laws") or []:
            j = (law.get("jurisdiction") or q["jurisdiction"]).upper()
            title = re.sub(r"\s*\((Cth|NSW|Vic|Qld|WA|SA|Tas|ACT|NT)\)\s*$", "", law.get("title") or "")
            rid, url = law.get("register_id") or "", law.get("register_url") or ""
            if not rid:
                hit = cat.get(law_stem(title), {}).get(j)
                if hit and law_stem(hit["name"]) == law_stem(title):
                    rid, url = hit["id"], url or hit["url"]
            out.append((j, rid, title, url))
        return out

    def add(signal, regime, item, label, js, detail, url="", reqs=(), laws=()):
        js = [j for j in JUR if j in set(js)]
        laws = list(dict.fromkeys(laws))
        for law in laws:
            law_rows.append(
                {
                    "signal": signal,
                    "regime": regime or "",
                    "item": item,
                    "jurisdiction": law[0],
                    "register_id": law[1],
                    "law": law[2],
                    "url": law[3],
                    "requirements": " ".join(r for r in reqs if r.split("-")[0].upper() == law[0]) or "",
                }
            )
        signals.append(
            {
                "signal": signal,
                "regime": regime or "",
                "item": item,
                "label": label,
                "jurisdictions": " ".join(js),
                "n": len(js),
                "cth_and_state": "yes" if "CTH" in js and any(j in STATES for j in js) else "",
                "detail": detail,
                "url": url,
                "requirements": " ".join(reqs),
                "laws": "; ".join(f"{j} {rid or 'no id'}: {t}" for j, rid, t, _ in laws),
            }
        )

    # Same requirement in several jurisdictions, with the jurisdictions the gap log says lack it. Existing settings
    # (register items) of the same family count too: a jurisdiction may hold the setting with no business duty to
    # draft, such as a lottery run by a State body.
    fam: dict[str, list[dict]] = defaultdict(list)
    for q in reqs:
        fam[q["family"]].append(q)
    rec_regime = {rec: rid for rid, r in regimes.items() for rec in r.get("records") or []}
    set_fam = settings()
    fam_names, _ = load_families()
    missing: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for g in gaps:
        missing[g["family"]][g["status"]].append(g["jurisdiction"])
    for f, qs in sorted(fam.items()):
        js = {q["jurisdiction"] for q in qs}
        held = {r["jurisdiction"] for r in set_fam.get(f, [])} - js
        if len(js | held) < 2:
            continue
        nf = sorted(set(missing[f].get("not-found", [])) - js - held)
        unk = sorted((set(missing[f].get("blocked", [])) | set(missing[f].get("not-searched", []))) - js - held)
        detail = f"In {len(js | held)} jurisdictions"
        if held:
            detail += f"; in {', '.join(j for j in JUR if j in held)} as a setting with no business duty drafted"
        if nf:
            detail += f"; not found in {', '.join(nf)}"
        if unk:
            detail += f"; not yet checked in {', '.join(unk)}"
        qs = sorted(qs, key=lambda q: JUR.index(q["jurisdiction"]) if q["jurisdiction"] in JUR else 99)
        extra = [r for r in set_fam.get(f, []) if r["jurisdiction"] in held]
        add(
            "same-requirement",
            qs[0].get("regime"),
            f,
            qs[0]["title"],
            js | held,
            detail,
            reqs=[q["id"] for q in qs] + [r["id"] for r in extra],
            laws=[x for q in qs for x in q_laws(q)] + [x for r in extra for x in rec_laws(r)],
        )

    # The same existing setting in several jurisdictions, where no requirement family matches it.
    for f, rs in sorted(set_fam.items()):
        js = {r["jurisdiction"] for r in rs}
        if f in fam or len(js) < 2:
            continue
        add(
            "same-setting",
            (Counter(rec_regime[r["id"]] for r in rs if r["id"] in rec_regime).most_common(1) or [("", 0)])[0][0],
            f,
            fam_names[f].title if f in fam_names else rs[0]["title"],
            js,
            f"In {len(js)} jurisdictions as an existing setting",
            reqs=[r["id"] for r in rs],
            laws=[x for r in rs for x in rec_laws(r)],
        )

    # The same law name in several jurisdictions, with the text compared where the corpus holds it.
    cited: dict[str, set[str]] = defaultdict(set)  # law stem -> regimes whose requirements cite it
    for q in reqs:
        for law in q.get("laws") or []:
            if law.get("title") and q.get("regime"):
                cited[law_stem(law["title"])].add(q["regime"])
    multi = {s: v for s, v in cat.items() if len(v) >= 2}
    relevant = {
        s: v for s, v in multi.items() if s in cited or any(x["call"] in ("Y", "L") or x["reqs"] for x in v.values())
    }
    old = {}
    if (OUT / "same_name_laws.csv").exists():
        with (OUT / "same_name_laws.csv").open(encoding="utf-8") as fh:
            old = {r["stem"]: r for r in csv.DictReader(fh)}
    texts = compare_texts(set(multi)) or {
        s: {k: r[k] for k in ("compared", "shared_median", "text", "pairs")} for s, r in old.items() if r.get("text")
    }
    same_name = []
    for s, v in sorted(multi.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        js = [j for j in JUR if j in v]
        kind = (
            "referral"
            if any(REFERRAL.search(x["name"]) for x in v.values())
            else texts.get(s, {}).get("text", "not compared")
        )
        name = v[js[0]]["name"]
        row = {
            "stem": s,
            "name": re.sub(r"\s*\((Cth|Cwlth|NSW|Vic|Qld|WA|SA|Tas|ACT|NT)\)\s*$", "", name),
            "jurisdictions": " ".join(js),
            "n": len(js),
            "cth": "yes" if "CTH" in v else "",
            "regimes": " ".join(sorted(cited.get(s, ()))),
            "business_relevant": "yes" if s in relevant else "",
            "kind": kind,
            **{k: texts.get(s, {}).get(k, "") for k in ("compared", "shared_median", "pairs")},
            "names": " | ".join(f"{j}: {v[j]['name']}" for j in js),
            "register_ids": " | ".join(f"{j}: {v[j]['id']}" for j in js),
        }
        same_name.append(row)
        if kind == "referral" or s not in relevant:
            continue
        regs = sorted(cited.get(s, ())) or [""]
        for rg in regs:
            share = (
                f"median {round(float(row['shared_median']) * 100)}% of passages shared"
                if row["shared_median"] != ""
                else ""
            )
            how = {
                "near copy": "Near copy",
                "partly shared": "Text partly shared",
                "own text": "Text written separately",
            }.get(kind, "Text not compared")
            add(
                "same-law-name",
                rg,
                s,
                row["name"],
                js,
                how + (f" ({share})" if share else ""),
                laws=[(j, v[j]["id"], v[j]["name"], v[j]["url"]) for j in js],
            )

    # Regime layers where the Commonwealth and the states do the same thing.
    for rid, r in regimes.items():
        tiers: dict[str, set[str]] = defaultdict(set)
        who: dict[str, list[str]] = defaultdict(list)
        for lay in r.get("layers") or []:
            tiers[lay.get("function")].add(lay.get("tier"))
            who[lay.get("function")].append(lay.get("who") or "")
        for fn, ts in sorted(tiers.items()):
            if "cth" in ts and "state" in ts:
                add(
                    "both-tiers-same-function",
                    rid,
                    f"{rid}:{fn}",
                    "; ".join(who[fn]),
                    ["CTH", *STATES],
                    f"Commonwealth and state bodies both {VERB.get(fn, fn)}",
                )
        for i in r.get("issues") or []:
            if i.get("tag") in ("duplicative", "cth-state-overlap", "multi-agency"):
                ev = (i.get("evidence") or [{}])[0]
                js = i.get("jurisdictions") or (["CTH", *STATES] if i["tag"] == "cth-state-overlap" else [])
                add(
                    "register-issue",
                    rid,
                    f"{rid}:{i['tag']}",
                    i.get("what", ""),
                    js,
                    f"{ISSUE[i['tag']]}, as reported by {ev.get('publisher', 'a source')}"
                    + (f", {ev['year']}" if ev.get("year") else ""),
                    ev.get("url", ""),
                )

    # One requirement whose same function is done at both tiers.
    with (LEG / "requirement_agencies.csv").open(encoding="utf-8") as fh:
        ag = list(csv.DictReader(fh))
    byq: dict[tuple[str, str], set[str]] = defaultdict(set)
    for a in ag:
        byq[(a["requirement"], a["function"])].add(a["tier"])
    qmap = {q["id"]: q for q in reqs}
    for (qid, fn), ts in sorted(byq.items()):
        q = qmap.get(qid)
        if q and "cth" in ts and "state" in ts:
            js = [q["jurisdiction"]] + (["CTH"] if q["jurisdiction"] != "CTH" else list(STATES))
            add(
                "shared-administration",
                q.get("regime"),
                qid,
                q["title"],
                js,
                f"Commonwealth and state bodies both {VERB.get(fn, fn)}",
                reqs=[qid],
                laws=q_laws(q),
            )

    # Commonwealth and state requirements of the same kind in the same regime, with the reviews of each pair.
    reviews = {
        (r["cth"], r["state"]): (r["verdict"], r["reason"]) for r in load_json(REG / "overlap-reviews.json")["pairs"]
    }
    states_by: dict[tuple[str, str], dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for q in reqs:
        if q["jurisdiction"] != "CTH" and q.get("regime"):
            states_by[(q["regime"], q.get("kind"))][q["family"]].add(q["jurisdiction"])
    for q in reqs:
        if q["jurisdiction"] != "CTH" or not q.get("regime") or q["family"].startswith("award-"):
            continue
        fams = states_by.get((q["regime"], q.get("kind")), {})
        for f, js in sorted(fams.items()):
            text = f"{q['title']} {q.get('what') or ''}"
            seen = reviews.get((q["family"], f))
            how = f"{seen[0]}: {seen[1]}" if seen else "split by coverage" if SPLIT.search(text) else "check"
            others = sorted(fam[f], key=lambda x: JUR.index(x["jurisdiction"]))
            add(
                "cth-state-pair",
                q["regime"],
                f"{q['family']}|{f}",
                f"{q['title']} / {fam[f][0]['title']}",
                ["CTH", *js],
                how,
                reqs=[q["id"]] + [x["id"] for x in others],
                laws=q_laws(q) + [y for x in others for y in q_laws(x)],
            )

    # Register sources that themselves describe duplication.
    pat = re.compile(r"duplicat|overlap", re.I)
    for folder in ("records", "recommendations", "evaluations"):
        for f in sorted((REG / folder).glob("*.json")):
            d = load_json(f)
            txt = json.dumps(d, ensure_ascii=False)
            if not pat.search(re.sub(r"later years overlap", "", txt)):
                continue
            j = d.get("jurisdiction")
            js = [j] if isinstance(j, str) and j.upper() in JUR else []
            laws = [
                (
                    (d.get("jurisdiction") or "").upper(),
                    x.get("register_id") or "",
                    x.get("title") or "",
                    x.get("register_url") or "",
                )
                for x in d.get("instruments") or []
                if isinstance(x, dict)
            ]
            add(
                "source-says-duplication",
                rec_regime.get(d.get("id"), ""),
                f"{folder}/{d.get('id')}",
                d.get("title", ""),
                [x.upper() for x in js],
                {
                    "records": "A register record",
                    "recommendations": "A register recommendation",
                    "evaluations": "A register evaluation",
                }[folder],
                laws=laws,
            )

    signals.sort(key=lambda r: (r["signal"], r["regime"], r["item"]))
    cols = [
        "signal",
        "regime",
        "item",
        "label",
        "jurisdictions",
        "n",
        "cth_and_state",
        "detail",
        "url",
        "requirements",
        "laws",
    ]
    with (OUT / "overlap_signals.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(signals)
    law_rows.sort(
        key=lambda r: (
            r["regime"],
            r["signal"],
            r["item"],
            JUR.index(r["jurisdiction"]) if r["jurisdiction"] in JUR else 99,
        )
    )
    with (OUT / "overlap_laws.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(
            fh, fieldnames=["regime", "signal", "item", "jurisdiction", "register_id", "law", "url", "requirements"]
        )
        w.writeheader()
        w.writerows(law_rows)
    with (OUT / "same_name_laws.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(same_name[0]))
        w.writeheader()
        w.writerows(same_name)

    # Rank the regimes.
    kinds = [
        "same-requirement",
        "same-setting",
        "same-law-name",
        "both-tiers-same-function",
        "shared-administration",
        "register-issue",
        "cth-state-pair",
        "source-says-duplication",
    ]
    ranks = []
    for rid in sorted(regimes):
        mine = [s for s in signals if s["regime"] == rid]
        if not mine:
            continue
        row = {"regime": rid, "name": regimes[rid].get("name", rid), "consistency": regimes[rid].get("consistency", "")}
        row.update({k: sum(1 for s in mine if s["signal"] == k) for k in kinds})
        row["cth_state_overlaps"] = sum(
            1 for s in mine if s["signal"] == "cth-state-pair" and OVERLAP.match(s["detail"])
        )
        row["cth_state_to_check"] = sum(1 for s in mine if s["signal"] == "cth-state-pair" and s["detail"] == "check")
        row["cth_and_state_signals"] = sum(
            1 for s in mine if s["cth_and_state"] and (s["signal"] != "cth-state-pair" or OVERLAP.match(s["detail"]))
        )
        row["all_signals"] = len(mine)
        named = {(r["jurisdiction"], r["register_id"] or r["law"]) for r in law_rows if r["regime"] == rid}
        row["laws_named"] = len(named)
        row["cth_laws_named"] = sum(1 for j, _ in named if j == "CTH")
        ranks.append(row)
    ranks.sort(key=lambda r: (-r["cth_and_state_signals"], -r["all_signals"], r["regime"]))
    with (OUT / "regime_overlap.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ranks[0]))
        w.writeheader()
        w.writerows(ranks)

    # For the map page: families, law names and regimes, each with its signals.
    page = {"families": {}, "laws": {}, "regimes": {r["regime"]: r for r in ranks}, "signals": defaultdict(list)}
    for s in signals:
        if s["signal"] in ("same-requirement", "same-setting"):
            page["families"][s["item"]] = {"jurisdictions": s["jurisdictions"].split(), "detail": s["detail"]}
        page["signals"][s["regime"]].append(
            {k: s[k] for k in ("signal", "item", "label", "jurisdictions", "cth_and_state", "detail", "url")}
        )
    for r in same_name:
        page["laws"][r["stem"]] = {
            k: r[k] for k in ("name", "jurisdictions", "kind", "shared_median", "business_relevant")
        }
    page["signals"] = dict(page["signals"])
    (OUT / "overlap.json").write_text(json.dumps(page, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(Counter(s["signal"] for s in signals))
    print(
        f"{len(same_name)} law names in 2+ jurisdictions ({len(relevant)} business-relevant); "
        f"{sum(1 for s in signals if s['cth_and_state'])} signals span the Commonwealth and a state"
    )


if __name__ == "__main__":
    main()
