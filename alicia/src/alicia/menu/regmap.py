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


def load_map(path: Path, menu: dict | None = None) -> dict:
    """One map for the page: its nodes and links trimmed to the fields shown, the ALICIA items that cite each law,
    and the jurisdiction summary."""
    data = json.loads(path.read_text("utf-8"))
    index, titles = _register_index(menu), _titles(menu)
    nodes = []
    for n in data["nodes"]:
        m = {k: n[k] for k in NODE_KEYS if n.get(k) not in (None, "", [])}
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
    }


# Kinds of node that are a law or an instrument, and so can sit on more than one map.
LAW_TYPES = {"law", "other-law", "principal-law", "instrument", "code-of-practice", "amending-law"}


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
    maps = [load_map(p, menu) for p in map_files(base)]
    cross_link(maps)
    return {
        "maps": maps,
        "states": STATE_SHORT,
        "repo": repo,
        "generated": (menu or {}).get("generated"),
    }
