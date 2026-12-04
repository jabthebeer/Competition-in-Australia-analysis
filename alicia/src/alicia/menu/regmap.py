"""Regulatory map (``regulatory-map.html``): a principal law and the instruments that sit within it, as a graph.

Owner request, 27 November 2026 (DECISIONS E-600): an Obsidian-style node-and-link view in which a main law links to
the instruments under it. The National Construction Code is the first map; its purpose is to show how adoption of the
code varies between the states and territories.

Each map is one file, ``data/processed/<topic>/regulatory_map.json``, in the shape set out in
``docs/plan_ncc_ingestion.md``, section 7, so a later map (work health and safety, food) needs no change here. This
module reads the files as they are, adds to each node the ALICIA register items that cite the same law, and works out
the per-jurisdiction summary shown under the graph. It does not change the data.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .growth import STATE_SHORT

ROOT = Path(__file__).resolve().parents[4]
MAPS = ROOT / "data" / "processed"
# Node fields the page uses; anything else in the file stays in the file.
NODE_KEYS = (
    "id",
    "type",
    "label",
    "jurisdiction",
    "url",
    "register_id",
    "register_records",
    "title",
    "code",
    "industry",
    "adoption",
    "transition",
    "agency",
    "topic",
    "provisions_varied",
    "inserted",
    "replaced",
    "deleted",
    "source",
    "what",
    "consistency",
    "kind",
    "matched",
)
LINK_KEYS = ("source", "target", "relation", "jurisdiction", "weight", "topic", "basis")
JURISDICTIONS = tuple(STATE_SHORT)
# The notes on how each map is built and its limits, by the map's folder.
METHODS = {"ncc": ("docs/ncc_variability.md", "docs/plan_ncc_ingestion.md")}
# Maps of register regimes (DECISIONS E-601), built by alicia/scripts/regime_maps.py.
REGIME_MAPS = (
    "work-health-and-safety",
    "employment-law",
    "energy-markets",
    "health-practitioners-and-facilities",
    "financial-services",
    # Second batch (DECISIONS E-602).
    "building-licensing-and-approvals",
    "environment-protection",
    "biosecurity",
    "therapeutic-goods-and-poisons",
    "tobacco-and-vapes",
    "fisheries",
)
METHODS.update({m: ("docs/regime_maps.md", "docs/plan_ncc_ingestion.md") for m in REGIME_MAPS})
# Every map's overlap tags come from the overlap screen (DECISIONS E-604).
METHODS = {k: (*v, "docs/overlap_screen.md") for k, v in METHODS.items()}
# The order maps are offered in: the National Construction Code first, then the regimes as listed.
ORDER = ("ncc", *REGIME_MAPS)


def map_files(base: Path = MAPS) -> list[Path]:
    """Every regulatory map the build can find, in folder order."""
    found = base.glob("*/regulatory_map.json")
    return sorted(
        found, key=lambda p: (ORDER.index(p.parent.name) if p.parent.name in ORDER else len(ORDER), p.parent.name)
    )


def _register_index(menu: dict | None) -> dict[tuple[str, str], list[dict]]:
    """The ALICIA register items that cite each law, keyed by jurisdiction and the law's id in its official register.
    Register ids repeat between states (each state numbers its own Acts), so the jurisdiction is part of the key."""
    index: dict[tuple[str, str], dict[str, str]] = {}
    if not menu:
        return {}

    def add(j, reg_id, item):
        if reg_id and j:
            index.setdefault((str(j).upper(), str(reg_id)), {})[item["id"]] = item["title"]

    for r in menu.get("records", []):
        j = r.get("jurisdiction")
        for x in r.get("instruments", []) or []:
            add(j, x.get("register_id"), r)
        for law in r.get("laws", []) or []:
            add(j, law.get("registerId"), r)
        for q in r.get("requirements", []) or []:
            for law in q.get("laws", []) or []:
                add(q.get("jurisdiction") or j, law.get("registerId"), q)
    return {k: [{"id": i, "title": t} for i, t in sorted(v.items())] for k, v in index.items()}


def _titles(menu: dict | None) -> dict[str, str]:
    out: dict[str, str] = {}
    for r in (menu or {}).get("records", []):
        out[r["id"]] = r["title"]
        for q in r.get("requirements", []) or []:
            out[q["id"]] = q["title"]
    return out


def summary(data: dict) -> dict:
    """Per jurisdiction: provisions varied in each volume, variation sets, laws giving effect to the code, other laws
    the state lists, and each adoption's date and transition. Volumes are the nodes a variation set's area sits in."""
    nodes = {n["id"]: n for n in data["nodes"]}
    contains = {lk["target"]: lk["source"] for lk in data["links"] if lk["relation"] == "contains"}
    volumes = [n for n in data["nodes"] if n["type"] == "volume"]
    # Regime maps also carry Commonwealth laws, so they get a Commonwealth row; the code map has none.
    regime = not volumes
    rows = {
        j: {"j": j, "byVolume": {}, "provisions": 0, "sets": 0, "laws": 0, "otherLaws": 0, "adoptions": []}
        for j in (("CTH",) if regime else ()) + JURISDICTIONS
    }
    for lk in data["links"]:
        j = lk.get("jurisdiction")
        if j not in rows:
            continue
        rel = lk["relation"]
        if rel == "varies-area":
            vol = contains.get(lk["target"])
            w = lk.get("weight") or 0
            rows[j]["byVolume"][vol] = rows[j]["byVolume"].get(vol, 0) + w
            rows[j]["provisions"] += w
            rows[j]["sets"] += 1
        elif rel in ("gives-effect-to", "consolidated-into"):
            rows[j]["laws"] += 1
        elif rel == "read-with":
            rows[j]["otherLaws"] += 1
        elif rel == "adopted-as":
            a = nodes[lk["target"]]
            rows[j]["adoptions"].append(
                {
                    "id": a["id"],
                    "edition": nodes[lk["source"]]["label"],
                    "adoption": a.get("adoption"),
                    "transition": a.get("transition"),
                }
            )
    # Maps of regimes: principal laws, the instruments made under them and the register requirements, by jurisdiction.
    for n in data["nodes"]:
        j = n.get("jurisdiction")
        if j not in rows:
            continue
        key = {
            "principal-law": "principal",
            "instrument": "instruments",
            "code-of-practice": "codes",
            "award": "awards",
            "requirement": "requirements",
        }.get(n["type"])
        if key:
            rows[j][key] = rows[j].get(key, 0) + 1
    used = [v for v in volumes if any(r["byVolume"].get(v["id"]) for r in rows.values())]
    editions = sorted({a["edition"] for r in rows.values() for a in r["adoptions"]})
    return {
        "volumes": [{"id": v["id"], "label": v["label"]} for v in used],
        "editions": editions,
        "kind": "code" if volumes else "regime",
        "rows": [r for r in rows.values() if r["sets"] or r["adoptions"] or r["laws"] or r.get("principal")],
    }


def load_map(path: Path, menu: dict | None = None, ctx: dict | None = None) -> dict:
    """One map for the page: its nodes and links trimmed to the fields shown, the ALICIA items that cite each law,
    the overlap tags (when ``ctx`` from ``overlap_context`` is given) and the jurisdiction summary."""
    data = json.loads(path.read_text("utf-8"))
    index, titles = _register_index(menu), _titles(menu)
    ov = tag_map(path.parent.name, data["nodes"], ctx) if ctx else {"nodes": {}}
    nodes = []
    for n in data["nodes"]:
        m = {k: n[k] for k in NODE_KEYS if n.get(k) not in (None, "", [])}
        if n["id"] in ov["nodes"]:
            m["ov"] = ov["nodes"][n["id"]]["cat"]
            m["tags"] = ov["nodes"][n["id"]]["tags"]
        key = (str(n.get("jurisdiction", "")).upper(), str(n.get("register_id")))
        items = {i["id"]: i["title"] for i in index.get(key, [])} if n.get("register_id") else {}
        for rid in n.get("register_records") or []:
            items.setdefault(rid, titles.get(rid, rid))
        if items:
            m["alicia"] = [{"id": i, "title": t} for i, t in sorted(items.items())]
        m.pop("register_records", None)
        nodes.append(m)
    links = [{k: lk[k] for k in LINK_KEYS if lk.get(k) not in (None, "")} for lk in data["links"]]
    parents = {lk["target"] for lk in data["links"]}
    root = next((n for n in data["nodes"] if n["id"] not in parents and n["type"] != "law"), data["nodes"][0])
    rel = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.name
    return {
        "id": path.parent.name,
        "title": root["label"],
        "root": root["id"],
        "note": data.get("note", ""),
        "builtOn": data.get("built_on"),
        "file": rel,
        "methods": list(METHODS.get(path.parent.name, ())),
        "nodes": nodes,
        "links": links,
        "summary": summary(data),
        "overlap": {k: v for k, v in ov.items() if k != "nodes"},
    }


# Kinds of node that are a law or an instrument, and so can sit on more than one map.
LAW_TYPES = {"law", "other-law", "principal-law", "instrument", "code-of-practice", "amending-law"}
OVERLAP = ROOT / "data" / "processed" / "overlap" / "overlap.json"
REGISTER = ROOT / "regulation-register"
# The overlap tags (DECISIONS E-604), in the order one wins over another when a part has several.
CATS = ("both", "varies", "repeated", "national", "single")
# The regime whose overlap signals each map shows, where the map's folder is not itself a regime.
MAP_REGIME = {"ncc": "building-licensing-and-approvals"}
STATES = tuple(j for j in STATE_SHORT if j != "CTH")


def law_stem(title: str) -> str:
    """A law's name without its jurisdiction, number or year, so the same law in two places has the same stem."""
    s = (title or "").strip()
    for _ in range(2):  # "... 2017 (2017-404) (NSW)": the jurisdiction, then NSW's number
        s = re.sub(r"\s*\((Cth|Cwlth|NSW|Vic|Qld|WA|SA|Tas|ACT|NT)\)\s*$", "", s)
        s = re.sub(r"\s*\(\d{4}-\d+\)\s*$", "", s)
    s = re.sub(r"\s+(No\.?\s*\d+\s*)?(of\s*)?\d{4}\s*$", "", s)
    s = re.sub(r"\bRegulations\b", "Regulation", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def overlap_context(register: Path = REGISTER, overlap: Path = OVERLAP) -> dict:
    """What the overlap tags draw on: the overlap screen's output, each register requirement's family and the
    jurisdictions holding each family, the gap log by family, and each regime's issues."""
    ov = json.loads(overlap.read_text("utf-8")) if overlap.exists() else {}
    fam_of, fam_js = {}, {}
    for f in sorted((register / "requirements").glob("*/*.json")):
        q = json.loads(f.read_text("utf-8"))
        if q.get("tier") not in ("state", "cth"):
            continue
        fam_of[q["id"]] = q["family"]
        fam_js.setdefault(q["family"], {})[q["jurisdiction"]] = q["id"]
    gaps: dict[str, dict[str, str]] = {}
    gp = register / "requirement-gaps.json"
    for g in json.loads(gp.read_text("utf-8"))["gaps"] if gp.exists() else []:
        gaps.setdefault(g["family"], {})[g["jurisdiction"]] = g["status"]
    issues = {}
    for f in sorted((register / "regimes").glob("*.json")):
        r = json.loads(f.read_text("utf-8"))
        issues[f.stem] = r.get("issues") or []
    return {"ov": ov, "fam_of": fam_of, "fam_js": fam_js, "gaps": gaps, "issues": issues}


def pct(share) -> str:
    return f"{round(float(share) * 100)}%"


def _names(js) -> str:
    js = [j for j in ("CTH", *STATES) if j in set(js)]
    return ", ".join("Commonwealth" if j == "CTH" else STATE_SHORT.get(j, j) for j in js)


def tag_map(map_id: str, nodes: list[dict], ctx: dict) -> dict:
    """Overlap tags for one map's parts (DECISIONS E-604), and the map's overlap summary.

    Each tag is a category and a sentence saying why: ``both`` (the Commonwealth and a state make the rule), ``varies``
    (repeated, but the text differs or some jurisdictions do not have it), ``repeated`` (in several jurisdictions with
    no difference found), ``national`` (a Commonwealth rule with no state version) or ``single`` (in one state or
    territory only). A part's ``cat`` is its first tag in that order.
    Parts the screen says nothing about get no tag."""
    ov = ctx.get("ov") or {}
    laws = ov.get("laws", {})
    regime = MAP_REGIME.get(map_id, map_id)
    signals = (ov.get("signals") or {}).get(regime, [])
    pair = {}
    for s in signals:
        if s["signal"] == "cth-state-pair" and re.match(r"(partial )?overlap:", s["detail"]):
            a, b = s["item"].split("|")
            for f, other in ((a, s["label"].split(" / ")[-1]), (b, s["label"].split(" / ")[0])):
                pair.setdefault(f, []).append(
                    f"{s['detail'].split(':')[0].capitalize()} with “{other}”: {s['detail'].split(': ', 1)[1]}"
                )
    uneven = {}
    for i in ctx.get("issues", {}).get(regime, []):
        if i.get("tag") in ("inconsistent", "local-variation"):
            for j in i.get("jurisdictions") or []:
                uneven.setdefault(j.upper(), []).append(i.get("what", ""))
    out, rows = {}, {}
    for n in nodes:
        tags = []
        j = str(n.get("jurisdiction", "")).upper()
        t = n.get("type")
        if t == "requirement":
            fam = next((ctx["fam_of"][r] for r in n.get("register_records") or [] if r in ctx["fam_of"]), None)
            if fam:
                for p in pair.get(fam, []):
                    tags.append(("both", p))
                held = ctx["fam_js"].get(fam, {})
                gaps = ctx["gaps"].get(fam, {})
                nf = sorted(k for k, v in gaps.items() if v == "not-found" and k not in held)
                if len(held) >= 2:
                    if "CTH" in held and any(k in STATES for k in held):
                        tags.append(("both", f"The register has this requirement for {_names(held)}."))
                    elif nf:
                        tags.append(
                            (
                                "varies",
                                f"The register has it for {_names(held)}; searched for and not found in {_names(nf)}.",
                            )
                        )
                    else:
                        tags.append(("repeated", f"The register has it for {_names(held)}."))
                elif "CTH" in held:
                    tags.append(("national", "A Commonwealth requirement: the register has no state version of it."))
                elif len(held) == 1:
                    tags.append(
                        (
                            "single",
                            "The register has this requirement for this jurisdiction only"
                            + (f"; searched for and not found in {_names(nf)}." if nf else "."),
                        )
                    )
                rows.setdefault(fam, {"family": fam, "label": n.get("label"), "held": held, "gaps": gaps})
        elif t in LAW_TYPES:
            info = laws.get(law_stem(n.get("title") or n.get("label", "")))
            if info:
                js = info["jurisdictions"].split()
                kind, share = info.get("kind"), info.get("shared_median")
                if "CTH" in js and any(k in STATES for k in js):
                    tags.append(("both", f"A law of this name is in force for {_names(js)}."))
                if kind == "near copy":
                    tags.append(
                        (
                            "repeated",
                            f"A near copy is in force in {_names(js)} (median {pct(share)} of passages shared).",
                        )
                    )
                elif kind in ("partly shared", "own text"):
                    how = "partly shared" if kind == "partly shared" else "written separately"
                    tags.append(
                        (
                            "varies",
                            f"A law of this name is in force in {_names(js)}, but the text is {how} "
                            f"(median {pct(share)} of passages shared).",
                        )
                    )
                elif kind == "not compared":
                    tags.append(
                        ("repeated", f"A law of this name is in force in {_names(js)}; the texts were not compared.")
                    )
            elif n.get("register_id") and t in ("principal-law", "law", "instrument", "code-of-practice"):
                if j == "CTH":
                    tags.append(("national", "A Commonwealth law: no state catalogue lists a law of this name."))
                else:
                    tags.append(("single", "No other jurisdiction’s catalogue lists a law of this name."))
        elif t == "variation-set":
            tags.append(
                (
                    "varies",
                    f"{STATE_SHORT.get(j, j)} varies {n.get('provisions_varied', 0)} provisions of the code here.",
                )
            )
        elif t == "adoption":
            tags.append(("repeated", "Each state and territory adopts the same code, with its own variations."))
        elif t == "regime":
            for s in signals:
                if s["signal"] in ("both-tiers-same-function", "shared-administration"):
                    tags.append(("both", f"{s['detail']}: {s['label']}."))
                elif s["signal"] == "register-issue":
                    tags.append(("both" if s["cth_and_state"] else "repeated", f"{s['label']} ({s['detail']})"))
        if j in uneven and t in ("principal-law", "requirement", "law"):
            for w in uneven[j]:
                tags.append(("varies", f"The register notes: {w}"))
        if tags:
            tags.sort(key=lambda x: CATS.index(x[0]))
            out[n["id"]] = {"cat": tags[0][0], "tags": [{"cat": c, "text": w} for c, w in dict.fromkeys(tags)]}
    js_all = ("CTH", *STATES)
    grid = []
    for fam, r in sorted(rows.items(), key=lambda kv: (-len(kv[1]["held"]), kv[0])):
        cells = {}
        for k in js_all:
            if k in r["held"]:
                cells[k] = {"s": "has", "node": f"req-{r['held'][k]}"}
            elif k in r["gaps"]:
                cells[k] = {"s": "not-found" if r["gaps"][k] == "not-found" else "unknown"}
        grid.append({"family": fam, "label": r["label"], "cells": cells})
    summary = [
        {k: s[k] for k in ("signal", "label", "jurisdictions", "cth_and_state", "detail", "url")}
        for s in signals
        if s["signal"] != "cth-state-pair" or re.match(r"(partial )?overlap:", s["detail"])
    ]
    order = list((ov.get("regimes") or {}).keys())
    return {
        "nodes": out,
        "grid": grid,
        "signals": summary,
        "regime": regime,
        "rank": (ov.get("regimes") or {}).get(regime),
        "position": order.index(regime) + 1 if regime in order else None,
        "of": len(order),
    }


def _law_key(n: dict) -> tuple[str, str] | None:
    """The same law on two maps: the same jurisdiction and register id, or the same jurisdiction and title."""
    if n.get("type") not in LAW_TYPES or not n.get("jurisdiction"):
        return None
    j = str(n["jurisdiction"]).upper()
    if n.get("register_id"):
        return (j, f"id:{n['register_id']}")
    return (j, "title:" + re.sub(r"\s+", " ", re.sub(r"\s*\([^)]*\)$", "", n.get("label", ""))).strip().lower())


def cross_link(maps: list[dict]) -> None:
    """Give each law that is on more than one map the other maps it is on (DECISIONS E-602), as ``alsoOn``."""
    where: dict[tuple, list[tuple[str, str, str]]] = {}
    for m in maps:
        for n in m["nodes"]:
            k = _law_key(n)
            if k:
                where.setdefault(k, []).append((m["id"], m["title"], n["id"]))
    for m in maps:
        for n in m["nodes"]:
            k = _law_key(n)
            others = (
                [{"map": i, "title": t, "node": nid} for i, t, nid in where.get(k, []) if i != m["id"]] if k else []
            )
            if others:
                n["alsoOn"] = list({o["map"]: o for o in others}.values())


def payload(menu: dict | None = None, repo: str = "", base: Path = MAPS) -> dict:
    """The page's data: every map found, with the laws shared between maps linked, and the short forms of the
    jurisdictions."""
    files = map_files(base)
    ctx = overlap_context() if files else None
    maps = [load_map(p, menu, ctx) for p in files]
    cross_link(maps)
    return {
        "maps": maps,
        "states": STATE_SHORT,
        "repo": repo,
        "generated": (menu or {}).get("generated"),
    }
