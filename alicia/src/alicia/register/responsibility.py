"""Which department is responsible for each law (DECISIONS E-803).

Each government publishes a list of who administers which Act. ``alicia/scripts/act_administration.py`` reads the lists
into ``data/processed/legislation/act_administration.csv`` and, for federal laws, asks the Federal Register of
Legislation. This module matches the register's laws to them: an Act by its name and year, a regulation by the Act it
is made under, and a federal law by its register id.

Ministers delegate to their departments, so a law is shown under its department, with the minister second (owner
decision, 23 December 2026). New South Wales, Victoria and South Australia name only a minister against each Act;
``regulation-register/responsible-departments.json`` gives the department each minister's portfolio belongs to, with
its source, and which one applies where a minister has several.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ACTS = ROOT / "data" / "processed" / "legislation" / "act_administration.csv"
COMMONWEALTH = ROOT / "data" / "processed" / "legislation" / "cth_administering_departments.csv"
SETTINGS = ROOT / "regulation-register" / "responsible-departments.json"

PLACE = r" \((?:NSW|Vic|Qld|SA|WA|Tas|NT|ACT|Cth)\)"
# Words that a regulation's name adds to its Act's name, left out when looking for the parent Act.
FORM = re.compile(
    r"\b(?:act|regulations?|rules?|order|code|by laws?|amendment|national uniform legislation|general|fees?)\b"
    r"|\b(?:19|20)\d\d\b"
)
UNALLOCATED = "Not allocated to an Agency"


@dataclass(frozen=True)
class Holder:
    """One department, or a minister with no department named, and the part of the law it holds in the list's words."""

    department: str | None
    minister: str | None
    limits: str = ""


@dataclass(frozen=True)
class Responsible:
    holders: tuple[Holder, ...]  # the one that holds most of the law first
    via: str | None = None  # the Act whose entry was used, where it isn't the law itself


def frl_id(url: object) -> str | None:
    """The Federal Register of Legislation id in a law's address (C2004A00109, for example)."""
    m = re.search(r"legislation\.gov\.au/(?:Details/|Series/)?([A-Z]\w+)", str(url or ""))
    return m[1] if m else None


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", re.sub(PLACE, "", name).lower().replace("&", "and")).strip()


def _stem(name: str) -> str:
    return " ".join(FORM.sub(" ", _norm(name)).split())


def _mostly(limits: str) -> int:
    """Whoever holds the whole Act first, then the whole Act with exceptions, then parts of it."""
    if not limits.strip(" –-:."):
        return 0
    return 1 if re.match(r"\W*(except|whole)", limits, re.I) else 2


@lru_cache(maxsize=1)
def settings() -> dict:
    return json.loads(SETTINGS.read_text("utf-8"))


@lru_cache(maxsize=1)
def _lists() -> dict[str, tuple[dict[str, list[dict]], dict[str, list[dict]]]]:
    """For each state, its list's rows by the Act's name and by the name's stem."""
    out: dict[str, tuple[dict, dict]] = {}
    with ACTS.open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            by_name, by_stem = out.setdefault(r["jurisdiction"], ({}, {}))
            by_name.setdefault(_norm(r["act"]), []).append(r)
            by_stem.setdefault(_stem(r["act"]), []).append(r)
    return out


@lru_cache(maxsize=1)
def _commonwealth() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    with COMMONWEALTH.open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            out.setdefault(r["register_id"], []).append(r["department"])
    return out


def department_of(jurisdiction: str, minister: str, act: str = "") -> str | None:
    """The department a minister's portfolio belongs to: the one recorded for this Act, else for the minister, else the
    only one the minister has."""
    s = settings()["jurisdictions"].get(jurisdiction, {})
    chosen = [c for c in s.get("choices", []) if c["minister"] == minister]
    for c in chosen:
        if act and _norm(act) in {_norm(a) for a in c.get("acts", [])}:
            return c["department"]
    for c in chosen:
        if "acts" not in c:
            return c["department"]
    under = [d for d, ministers in s.get("departments", {}).items() if minister in ministers]
    return under[0] if len(under) == 1 else None


def _find(jurisdiction: str, law: str) -> tuple[list[dict], str | None]:
    """The list's rows for a law, and the Act they are filed under where it isn't the law itself."""
    by_name, by_stem = _lists().get(jurisdiction, ({}, {}))
    name = re.sub(r"^(.*\bAct \d{4}) \(\w+\), .*$", r"\1", re.split(r", as set out in", law)[0])
    aliases = settings()["jurisdictions"].get(jurisdiction, {}).get("aliases", {})
    alias = next((a for k, a in aliases.items() if name == k or name.startswith(k + " (")), None)
    rows = by_name.get(_norm(alias or name), [])
    if rows or re.search(r"\bAct \d{4}", alias or name):
        return rows, rows[0]["act"] if rows and alias else None
    rows = by_stem.get(_stem(name), [])
    if rows:
        return rows, rows[0]["act"]
    base = _stem(name.split(" (")[0])
    near = sorted((k for k in by_stem if base and (k == base or k.startswith(base + " "))), key=len)
    if not near:
        return [], None
    if near[0] == base:
        return by_stem[base], by_stem[base][0]["act"]
    # Several Acts could be the parent: only when the same department and minister hold them all.
    if len({(r["department"], r["minister"]) for k in near for r in by_stem[k]}) == 1:
        return by_stem[near[0]], " or ".join(by_stem[k][0]["act"] for k in near[:3])
    return [], None


def responsible(jurisdiction: str, law: str, url: object = None, named: tuple[str, ...] = ()) -> Responsible | None:
    """Who is responsible for a law. ``named``: for a federal law with several departments, the ones the register says
    administer the requirement, most important first, to put in front."""
    if jurisdiction == "CTH":
        departments = _commonwealth().get(frl_id(url) or "", []) or list(named[:1])
        order = {d: i for i, d in reversed(list(enumerate(named)))}
        departments = sorted(departments, key=lambda d: order.get(d, len(order)))
        return Responsible(tuple(Holder(d, None) for d in departments)) if departments else None
    rows, via = _find(jurisdiction, law)
    if not rows:
        return None
    holders = []
    for r in sorted(rows, key=lambda r: _mostly(r["limits"])):
        given = r["department"] if r["department"] != UNALLOCATED else ""
        holders.append(
            Holder(given or department_of(jurisdiction, r["minister"], r["act"]), r["minister"] or None, r["limits"])
        )
    return Responsible(tuple(holders), via)


def short_name(name: str) -> str:
    """The first words of a department's name, for narrow columns."""
    given = settings()["short_names"].get(name)
    if given:
        return given
    m = re.match(r"^(?:Department (?:of|for) (?:the )?|Ministry of |Minister for )?(.*)$", name)
    short = m[1] if m else name
    if len(short) > 36:
        parts = re.split(r", | and (?:the )?", short)
        two = ", ".join(parts[:2])
        short = two if len(two) <= 38 else parts[0]
    return short
