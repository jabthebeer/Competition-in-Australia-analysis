"""The Industry lens's table: what each of its three lenses finds in the register (DECISIONS E-803 to E-806).

- **Duplication** (``dup``): two or more governments, or several bodies, regulating the same thing.
- **Restrictiveness** (``res``): rules that prohibit or inhibit what a business does.
- **Complication** (``com``): areas where rules are unclear, conflict or involve many bodies.

``build()`` returns the page's ``items`` (one for each requirement, then the settings with no requirement of their own),
``rows`` (each lens's rows, pointing at items by their place in the list), ``own`` (the departments responsible) and the
counts. Field names are one or two letters because the page carries thousands of items:

- item: ``id`` in the register, ``t`` title, ``j`` jurisdiction, ``w`` what it asks, ``k`` kind, ``s`` severity score,
  ``b`` the ANZSIC subdivisions it reaches (or "all"), ``law`` [[title, address, provisions]], ``r`` who is responsible
  for each law (places in ``own``), ``q`` quote, ``loc`` provision, ``href`` link to it, ``n`` businesses reached,
  ``up`` the count is an upper bound, ``who`` [[body, function, tier, states?]], ``when`` it applies, ``lga`` and
  ``council`` for a council's rule;
- row: ``t`` title, ``c`` items by jurisdiction, ``l`` council items by state and council, then each lens's own fields.

The severity points, the pairs of rules and the rating of bans as caps are Claude's proposals and are drafts until the
owner reviews them. Methods: ``docs/industry_lens.md``.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from collections.abc import Iterable

from ..register import responsibility as R
from ..register import severity as S
from ..register.catalogue import default_register_dir
from ..register.regimes import Regime, load_regimes
from ..register.requirements import Requirement, reach_classes
from ..register.schema import ChangeRecord
from . import exposure as X

STATES = ("NSW", "VIC", "QLD", "SA", "WA", "TAS", "NT", "ACT")
QUOTE_CHARS = 260
ISSUE_QUOTE_CHARS = 300
MOST_LAWS = 3
# The kinds of rule that restrict what a business does, for the Restrictiveness lens.
RESTRICT = {"licence", "approval", "cap", "price-control", "registration"}
# Requirement families the register codes as a standard, a licence or "other", but whose text bans, caps or reserves
# something, or sets a price: rated as a cap or a price control. Gaming machine caps stay as coded (owner, E-407).
AS_CAP = {
    "acl-product-bans",
    "casino-licence",
    "electricity-retail-franchise",
    "exclusive-lottery-licence",
    "exclusive-wagering-licence",
    "interactive-gambling-prohibition",
    "pharmacy-ownership-restriction",
    "pharmacy-supermarket-restriction",
    "retail-trading-hours",
}
AS_PRICE = {
    "default-market-offer-cap",
    "regulated-retail-electricity-price",
    "taxi-maximum-fare",
    "towing-fee-cap",
}
# The tags on a regime's documented issues that count as duplication, and those that count as complication.
DUPLICATION = {"duplicative", "cth-state-overlap", "multi-agency"}
COMPLICATION = {
    "unclear-guidance": 3,
    "complex": 3,
    "cth-state-overlap": 2,
    "inconsistent": 2,
    "local-variation": 2,
    "multi-agency": 2,
}
FUNCTIONS = {
    "licenses": "licensing",
    "approves": "approvals",
    "inspects": "inspection and enforcement",
    "sets-rules": "rule-setting",
    "collects": "collection",
    "funds": "funding",
}
# Titles for reviewed pairs of federal and state rules (overlap-reviews.json): by the state family, else the federal.
PAIR_BY_STATE = {
    "art-provider-registration": "Fertility clinics and embryo research",
    "building-code-class-2-9": "Access rules for new buildings",
    "fuel-price-reporting": "Fuel reporting",
    "long-service-leave": "Long service leave",
    "pharmacy-premises-approval": "Approval of pharmacy premises",
}
PAIR_BY_CTH = {
    "interactive-wagering-cost-recovery-levy": "Wagering levies: cost recovery levy and state betting tax",
    "medicinal-cannabis-licence": "Medicinal cannabis supply",
    "self-exclusion-register-levy": "Wagering levies: self-exclusion levy and state betting tax",
    "tga-manufacturing-licence": "Making and wholesaling medicines",
}
# Council permits that sit on top of a state rule for the same business: Claude's matches, not reviewed.
COUNCIL_PAIRS = (
    (
        "council-shared-accommodation-approval",
        "boarding-house-notification",
        "Hostels and boarding houses",
        "A council approval and a state registration for the same premises",
    ),
    (
        "council-street-trading-permit",
        "food-business-registration",
        "Food vans and stalls",
        "A council street trading permit on top of the state food registration",
    ),
    (
        "council-animal-business-approval",
        "dog-breeder-registration",
        "Kennels and dog breeding",
        "A council animal business approval on top of the state breeder registration",
    ),
)
# The food safety review is about inspections, so it says nothing about who registers food businesses.
INSPECTIONS_ONLY = {"food-safety"}
# Every council permit sits in one area, whatever its regime.
COUNCIL_REGIME = "public-space-permits"
COUNCIL_ISSUE = {
    "tag": "local-variation",
    "what": "The same activity needs a different approval, or none, depending on the council. The trigger for an event "
    "permit ranges from any function on council property to 2,000 people. This rests on ALICIA's own comparison of 18 "
    "councils, not on an official review.",
    "jur": [],
    "st": "current",
    "pub": "",
    "yr": "",
    "url": "",
    "q": "",
}
EVERYWHERE = ("CTH", *STATES)
_PLACE = r"(?:NSW|Vic|Qld|SA|WA|Tas|NT|ACT|Cth)"

Cells = dict[str, list[int]]


def body_name(who: str) -> str:
    """The body the register names, shortened for the page: "WorkSafe Tasmania", not "Regulator under the Work Health
    and Safety Act 2012 (WorkSafe Tasmania)"."""
    m = re.match(
        r"^(?:Regulator|Regulatory [Aa]uthority|Competent Authority|Inspectors|Secretary) under .*\(([^()]+)\)$", who
    )
    if m and re.search(r"Work|Office|Relations|Regulator|Health", m[1]):
        who = m[1]
    who = re.sub(
        r"^(?:Chief [Ee]xecutive|CEO|Secretary|Director-[Gg]eneral) (?:of|for) the [Dd]epartment administering the ",
        "Department responsible for the ",
        who,
    )
    who = re.sub(r"^Minister administering the ", "Minister responsible for the ", who)
    return re.sub(rf" \({_PLACE}\)", "", who).strip()


def _names_department(who: str) -> bool:
    return bool(re.match(r"(Department|Attorney-General's Dep)", who))


class Owners:
    """The departments responsible for the laws on the page, each listed once and pointed at by its place."""

    def __init__(self) -> None:
        self.rows: list[dict] = []
        self._at: dict[str, int] = {}

    def add(self, jurisdiction: str, holders: Iterable[R.Holder]) -> int:
        """``d`` department, ``m`` its ministers, ``s`` its short name, ``x`` who else holds part of the law:
        [[department or None, [ministers]]]. ``d`` is None only where a list gives a minister no department."""
        first, *rest = holders
        ministers = [first.minister] if first.minister else []
        others: dict[str, list] = {}
        for h in rest:
            if first.department and h.department == first.department:
                if h.minister and h.minister not in ministers:
                    ministers.append(h.minister)
                continue
            held = others.setdefault(h.department or h.minister or "", [h.department, []])
            if h.minister and h.minister not in held[1]:
                held[1].append(h.minister)
        row = {"j": jurisdiction, "d": first.department, "m": ministers}
        if others:
            row["x"] = list(others.values())
        row["s"] = R.short_name(first.department or ministers[0])
        key = json.dumps(row)
        if key not in self._at:
            self._at[key] = len(self.rows)
            self.rows.append(row)
        return self._at[key]

    def of(self, jurisdiction: str, law: str, url: object, q: Requirement | None = None) -> int | None:
        named: list[str] = []
        if q and jurisdiction == "CTH":  # a federal law with several departments leads with the one that sets the rules
            entries = sorted(q.administration, key=lambda a: a.function != "sets-rules")
            named = [a.who for a in entries if a.tier == "cth" and _names_department(a.who)]
        found = R.responsible(jurisdiction, law, url, tuple(dict.fromkeys(named)))
        return self.add(jurisdiction, found.holders) if found else None


class Table:
    """The items, and where each sits: by family and jurisdiction, by family, state and council, and by regime."""

    def __init__(self, records: list[ChangeRecord], reqs: list[Requirement], classes: list[dict], cite) -> None:
        self.reqs = reqs
        self.classes = classes
        self.cite = cite
        self.subdivision = {c["code"]: c["subdivision"][:2] for c in classes}
        self.owners = Owners()
        self.items: list[dict] = []
        self.at: dict[str, int] = {}
        self.family: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
        self.local: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
        self.regime: dict[str, list[tuple[int, Requirement]]] = defaultdict(list)
        self.regimes: list[Regime] = load_regimes().regimes
        folder = default_register_dir()
        self.reviews = json.loads((folder / "overlap-reviews.json").read_text("utf-8"))["pairs"]
        families = json.loads((folder / "families.json").read_text("utf-8"))["families"]
        self.family_names = families if isinstance(families, dict) else {f["id"]: f for f in families}
        settings = {r.id: r for r in records if r.kind == "setting" and r.ended is None}
        shown = self._requirements(settings)
        self._settings(settings, shown)

    # ---- Items ------------------------------------------------------------------------------------------------------
    def reach(self, codes: Iterable[str]) -> str | list[str]:
        """The subdivisions a rule reaches, or "all" for one that leaves out at most 5 classes."""
        codes = set(codes)
        if len(codes) >= len(self.classes) - 5:
            return "all"
        return sorted({self.subdivision[c] for c in codes if c in self.subdivision})

    def under(self, codes: Iterable[str]) -> set[str]:
        """The classes in a list of divisions, subdivisions, groups and classes."""
        codes = list(codes)
        return {
            c["code"]
            for c in self.classes
            if any(c["division"] == k if len(k) == 1 else c["code"].startswith(k) for k in codes)
        }

    def _add(self, item: dict, jurisdiction: str, laws: list[tuple], q: Requirement | None = None) -> int:
        item["law"] = [[t, str(url) if url else None, provisions] for t, url, provisions in laws[:MOST_LAWS]]
        if "lga" not in item:
            held = [self.owners.of(jurisdiction, t, url, q) for t, url, _ in laws[:MOST_LAWS]]
            if any(x is not None for x in held):
                item["r"] = held
        self.items.append(item)
        return len(self.items) - 1

    def _rating(self, q: Requirement, settings: dict[str, ChangeRecord], shown: set[str]) -> tuple[str, int, str]:
        """The rule's kind, severity score and when it applies. A setting about the same law stands behind the
        requirement and lends it a cap's or price control's higher score."""
        coding = S.load_coding()
        severity = S.severity(q)
        kind, score = severity["kind"], severity["score"]
        for rid in q.records:
            if rid not in coding or rid not in settings:
                continue
            shown.add(rid)
            if coding[rid]["kind"] in ("cap", "price-control") and q.family == settings[rid].family:
                same_law = S.record_severity(rid)["score"]
                if same_law >= score:
                    kind, score = coding[rid]["kind"], same_law
        better = "cap" if q.family in AS_CAP else "price-control" if q.family in AS_PRICE else None
        if better and S.KIND_POINTS[better] >= S.KIND_POINTS[kind]:
            kind, score = better, S.score(better, severity["when"], severity["bound"])["score"]
        return kind, score, severity["when"]

    def _requirements(self, settings: dict[str, ChangeRecord]) -> set[str]:
        counts = X.load_counts()
        shown: set[str] = set()
        for q in self.reqs:
            codes = {c for r in q.reach for c in reach_classes(r)}
            kind, score, when = self._rating(q, settings, shown)
            reached = X.measure(
                X.requirement_pairs(q),
                q.jurisdiction,
                counts,
                q.tier == "local",
                X.conditional(q),
                X.size_basis(q.triggers)[0],
            )
            quoted = self.cite(q.sources[0], tuple(x.register_id or "" for x in q.laws), QUOTE_CHARS)
            item = {
                "id": q.id,
                "t": q.title,
                "j": q.jurisdiction,
                "w": q.what,
                "k": kind,
                "s": score,
                "b": self.reach(codes),
                "q": quoted["quote"],
                "loc": quoted["locator"],
                "href": quoted["href"],
                "n": reached["businesses"],
                "up": bool(reached["partial"]),
                "who": [
                    [body_name(a.who), a.function, a.tier, *([list(a.jurisdictions)] if a.jurisdictions else [])]
                    for a in q.administration
                ],
                "when": when,
            }
            if q.lga:  # a council administers its own rule, and the count of its businesses is not worked out
                del item["w"]
                item |= {"lga": q.lga, "council": q.lga_name, "n": None}
                item["who"] = [["", *w[1:]] for w in item["who"]]
            i = self._add(item, q.jurisdiction, [(x.title, x.register_url, x.provisions) for x in q.laws], q)
            self.at[q.id] = i
            if q.tier == "local":
                self.local[q.family][q.jurisdiction][q.lga].append(i)
            else:
                self.family[q.family][q.jurisdiction].append(i)
            if q.regime:
                self.regime[q.regime].append((i, q))
        return shown

    def _settings(self, settings: dict[str, ChangeRecord], shown: set[str]) -> None:
        """Settings that restrict entry or prices and have no requirement of their own."""
        coding = S.load_coding()
        for r in settings.values():
            if r.id in shown or r.id not in coding:
                continue
            rated = S.record_severity(r.id)
            if rated["kind"] not in RESTRICT:
                continue
            direct = [i.anzsic for i in r.industries if i.exposure == "direct"] or [i.anzsic for i in r.industries]
            codes = self.under(direct) if direct else {c["code"] for c in self.classes}
            item = {
                "id": r.id,
                "t": r.title,
                "j": r.jurisdiction,
                "w": r.summary,
                "k": rated["kind"],
                "s": rated["score"],
                "b": self.reach(codes),
                "href": next((str(x.register_url) for x in r.instruments if x.register_url), None),
                "up": True,
                "who": [],
                "when": rated["when"],
            }
            i = self._add(item, r.jurisdiction, [(x.title, x.register_url, x.provisions) for x in r.instruments])
            family = "pharmacy-ownership-restriction" if r.family == "pharmacy-ownership" else r.family
            self.family[family or r.id][r.jurisdiction].append(i)

    def family_name(self, family: str, cells: Iterable[list[int]]) -> str:
        """The family's own name, or the title most of its rules share."""
        ids = [i for v in cells for i in v]
        given = self.family_names.get(family)
        if isinstance(given, dict):
            given = given.get("name") or given.get("title") or given.get("label")
        if given and not any(i < len(self.reqs) for i in ids):  # named families are families of settings
            return given
        return Counter(self.items[i]["t"] for i in ids).most_common(1)[0][0]

    def own_rules(self, regime: str) -> Cells:
        """A regime's federal and state rules, by jurisdiction."""
        cells: Cells = defaultdict(list)
        for i, q in self.regime[regime]:
            if q.tier != "local":
                cells[q.jurisdiction].append(i)
        return cells


# ---- Parts shared by the lenses -------------------------------------------------------------------------------------
def _layer(layer) -> list:
    """A level of government's part in a whole regime."""
    return [layer.tier, layer.function, layer.who, *([list(layer.jurisdictions)] if layer.jurisdictions else [])]


def _issue(i) -> dict:
    first = i.evidence[0]
    return {
        "tag": i.tag,
        "what": i.what,
        "jur": list(i.jurisdictions),
        "st": i.status,
        "pub": first.publisher,
        "yr": first.year,
        "url": str(first.url),
        "q": (first.quote or "")[:ISSUE_QUOTE_CHARS],
    }


def _duplication_issues(g: Regime) -> list:
    return [i for i in g.issues if i.tag in DUPLICATION and i.status != "addressed"]


def confirmed(g: Regime, split: set[str]) -> int | dict:
    """Whether an official review says that several bodies do the same job in this regime. "Same job" needs evidence:
    one rule that names both bodies, a reviewed pair of rules, or a review of the area. 1 for the whole regime, 0 for
    none, or the states (``st``) and jobs (``fn``) the review covers."""
    issues = _duplication_issues(g)
    if not issues or g.id in split:
        return 0
    out: dict = {}
    if all(i.jurisdictions for i in issues):
        out["st"] = sorted({j for i in issues for j in i.jurisdictions})
    if g.id in INSPECTIONS_ONLY:
        out["fn"] = ["inspects"]
    return out or 1


# ---- Duplication ----------------------------------------------------------------------------------------------------
def _duplicate(title: str, level: str, base: int, why: str, cells: Cells, **more) -> dict:
    """One row. ``lv``: federal and state (fs), state and council (sc), across states (ss) or councils (cc), or several
    bodies at one level. ``parts``: the points and what each is for, with the states a part is limited to. ``own``: the
    points already count a shared job. ``cf``: see ``confirmed``. ``sp``: a desk review found different ground."""
    issues, split = more.get("issues", []), more.get("split", False)
    parts: list[list] = [[why, base]]
    if issues:
        points = max(1 if i.status == "partly-addressed" else 2 for i in issues)
        # A finding about one state counts only there.
        where = sorted({j for i in issues for j in i.jurisdictions}) if all(i.jurisdictions for i in issues) else []
        only = f" ({', '.join(where)} only)" if where else ""
        parts.append([f"An official review documents the duplication{only}", points, where])
    if split:
        parts.append(["A desk review found the two mostly cover different ground", -1])
    found = sum(1 for s in STATES if cells.get(s))
    if found >= 6:
        parts.append([f"Found in {found} of 8 states and territories", 1])
    return {
        "t": title,
        "lv": level,
        "s": sum(p[1] for p in parts),
        "parts": parts,
        "c": dict(cells),
        "l": more.get("local", {}),
        "iss": [_issue(i) for i in issues],
        "ly": [_layer(x) for x in more.get("layers", [])],
        "own": more.get("own", 1),
        "cf": more.get("cf", 0),
        "sp": int(split),
    }


def _split_regimes(t: Table) -> set[str]:
    """Regimes where a desk review found that the federal and state rules mostly cover different businesses."""
    families = {p["cth"] for p in t.reviews if p["verdict"] == "split by coverage"}
    return {g for g, rules in t.regime.items() for _, q in rules if q.family in families}


def _reviewed_pairs(t: Table) -> list[dict]:
    out = []
    for p in t.reviews:
        if p["verdict"] not in ("overlap", "partial overlap"):
            continue
        whole = p["verdict"] == "overlap"
        cells = {"CTH": t.family[p["cth"]]["CTH"]}
        cells |= {s: t.family[p["state"]][s] for s in STATES if t.family[p["state"]].get(s)}
        meets = "The same business meets both for the same activity. " if whole else "Some businesses meet both. "
        title = PAIR_BY_STATE.get(p["state"]) or PAIR_BY_CTH.get(p["cth"]) or t.items[cells["CTH"][0]]["t"]
        out.append(_duplicate(title, "fs", 5 if whole else 3, meets + p["reason"], cells, cf=1))
    return out


def _shared_functions(t: Table, g: Regime, split: set[str]) -> list[dict]:
    """The jobs that two levels of government both do in a regime."""
    jobs: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for x in g.layers:
        jobs[x.function][x.tier].append(x.who)
    issues, out = _duplication_issues(g), []
    for job, tiers in jobs.items():
        if job == "sets-rules" or len(tiers) < 2 or "state" not in tiers:
            continue
        level = "fs" if "cth" in tiers else "sc"
        cells: Cells = defaultdict(list)
        for i, q in t.regime[g.id]:
            if q.tier == "local" or job not in {a.function for a in q.administration}:
                continue
            councils = q.administered_by_councils or any(a.tier == "local" for a in q.administration)
            if q.tier == "cth" or level == "fs" or councils:
                cells[q.jurisdiction].append(i)
        if level == "sc":
            cells.pop("CTH", None)
        elif job in ("licenses", "approves"):  # no body recorded for the job: the regime's own licences and approvals
            for j in EVERYWHERE:
                if not cells.get(j):
                    cells[j] = [
                        i
                        for i, q in t.regime[g.id]
                        if q.jurisdiction == j and q.tier != "local" and q.kind in ("licence", "approval")
                    ]
        cells = {j: v for j, v in cells.items() if v}
        if not any(cells.get(s) for s in STATES):
            continue
        other_job = g.id in INSPECTIONS_ONLY and job != "inspects"
        out.append(
            _duplicate(
                f"{g.name}: {FUNCTIONS[job]}",
                level,
                2,
                f"{'Federal and state' if level == 'fs' else 'State and council'} bodies both do the {FUNCTIONS[job]}",
                cells,
                issues=[] if other_job else issues,
                split=g.id in split,
                layers=[x for x in g.layers if x.function == job],
                cf=0 if other_job else confirmed(g, split),
            )
        )
    return out


def _reviewed_regime(t: Table, g: Regime, split: set[str]) -> list[dict]:
    """A regime that a review calls duplicative, with no one job done at two levels."""
    issues, cells = _duplication_issues(g), t.own_rules(g.id)
    if not issues or not any(cells.get(s) for s in STATES):
        return []
    level = "fs" if cells.get("CTH") else "sc" if any(x.tier == "local" for x in g.layers) else "ss"
    why = "Several bodies regulate the same activity"
    return [_duplicate(g.name, level, 2, why, cells, issues=issues, layers=g.layers, cf=confirmed(g, split))]


def _joint_federal_rules(t: Table) -> list[dict]:
    """One federal rule, enforced by federal and state bodies. The state cells hold -1: the same federal rule."""
    out = []
    for i, q in (pair for rules in t.regime.values() for pair in rules):
        if q.tier != "cth":
            continue
        tiers: dict[str, set[str]] = defaultdict(set)
        for a in q.administration:
            tiers[a.function].add(a.tier)
        if any(f != "sets-rules" and {"cth", "state"} <= v for f, v in tiers.items()):
            why = "One federal rule that both federal and state bodies administer"
            out.append(_duplicate(q.title, "fs", 3, why, {"CTH": [i], **{s: [-1] for s in STATES}}, cf=1))
    return out


def _council_pairs(t: Table) -> list[dict]:
    out = []
    for council, state, title, why in COUNCIL_PAIRS:
        local = {s: dict(v) for s, v in t.local[council].items() if v and t.family[state].get(s)}
        cells = {s: t.family[state][s] for s in local}
        if local:
            why = f"{why} (an AI-assisted match, not reviewed)"
            out.append(_duplicate(title, "sc", 3, why, cells, local=local, cf=1))
    return out


def _repeated(t: Table) -> list[dict]:
    """Rules that each state, or each council, writes for itself."""
    out = []
    for family, v in list(t.family.items()):
        cells = {j: ids for j, ids in v.items() if j in STATES and ids}
        if len(cells) >= 2:
            why = "Each state makes its own version of the same requirement"
            out.append(_duplicate(t.family_name(family, v.values()), "ss", 1, why, cells, own=0))
    for family, v in list(t.local.items()):
        local = {s: dict(councils) for s, councils in v.items() if len(councils) >= 2}
        if local:
            title = t.family_name(family, [ids for councils in local.values() for ids in councils.values()])
            why = "Each council makes its own version of the same permit"
            out.append(_duplicate(title, "cc", 1, why, {}, local=local, own=0))
    return out


def duplication(t: Table) -> list[dict]:
    split = _split_regimes(t)
    rows = _reviewed_pairs(t)
    for g in t.regimes:
        rows += _shared_functions(t, g, split) or _reviewed_regime(t, g, split)
    return rows + _joint_federal_rules(t) + _council_pairs(t) + _repeated(t)


# ---- Restrictiveness ------------------------------------------------------------------------------------------------
def restrictiveness(t: Table) -> list[dict]:
    """A row for each family of rules that ban, cap, price, license, approve or register."""

    def keep(ids: list[int]) -> list[int]:
        return [i for i in ids if t.items[i]["k"] in RESTRICT]

    rows = []
    for family in sorted({*t.family, *t.local}):
        cells = {j: keep(v) for j, v in t.family[family].items() if keep(v)}
        local = {s: {k: keep(v) for k, v in councils.items() if keep(v)} for s, councils in t.local[family].items()}
        local = {s: councils for s, councils in local.items() if councils}
        if cells or local:
            named = cells.values() or [v for councils in local.values() for v in councils.values()]
            rows.append({"t": t.family_name(family, list(named)), "c": cells, "l": local})
    return rows


# ---- Complication ---------------------------------------------------------------------------------------------------
def _complication_points(g: Regime, issues: list, state: str | None) -> list[list]:
    """[[reason, points]] for one state, or for Australia (None)."""
    best: dict[str, int] = {}
    for i in issues:
        if state and i.jurisdictions and state not in i.jurisdictions:
            continue
        best[i.tag] = max(best.get(i.tag, 0), COMPLICATION[i.tag] - (i.status == "partly-addressed"))
    points: list[list] = [[tag, n] for tag, n in best.items()]
    if g.consistency in ("varies", "harmonised", "recognised"):
        points.append(["own-version", 1])
    if len({x.tier for x in g.layers}) == 3:
        points.append(["three-levels", 1])
    return points


def complication(t: Table) -> list[dict]:
    """A row for each regulatory regime a review found hard to follow, or where one rule has several bodies."""
    split, rows = _split_regimes(t), []
    for g in t.regimes:
        issues = [i for i in g.issues if i.tag in COMPLICATION and i.status != "addressed"]
        points = {s or "NAT": _complication_points(g, issues, s) for s in (None, *STATES)}
        local: dict = defaultdict(lambda: defaultdict(list))
        for i, q in t.regime[g.id]:
            if q.tier == "local":
                local[q.jurisdiction][q.lga].append(i)
        if g.id == COUNCIL_REGIME:
            local = defaultdict(lambda: defaultdict(list))
            for i, q in enumerate(t.reqs):
                if q.tier == "local":
                    local[q.jurisdiction][q.lga].append(i)
            rows.append(
                {
                    "t": "Council permits",
                    "b": sorted(set(t.subdivision.values())),
                    "p": {s: [["local-variation", 2], *p] for s, p in points.items()},
                    "iss": [COUNCIL_ISSUE],
                    "c": dict(t.own_rules(g.id)),
                    "l": local,
                    "loc": 1,
                }
            )
            continue
        several = any(len(who) > 1 for _, q in t.regime[g.id] for who in q.overlaps().values())
        if any(points.values()) or several:
            covered = t.under(g.coverage.anzsic) - t.under(g.coverage.exclude)
            rows.append(
                {
                    "t": g.name,
                    "b": t.reach(covered),
                    "p": points,
                    "iss": [_issue(i) for i in issues],
                    "c": dict(t.own_rules(g.id)),
                    "l": local,
                    "ly": [_layer(x) for x in g.layers],
                    "cf": confirmed(g, split),
                    "sp": int(g.id in split),
                }
            )
    return rows


def build(records: list[ChangeRecord], reqs: list[Requirement], classes: list[dict], cite) -> dict:
    """The page's items, rows, departments and counts. ``cite`` is ``lens.cite``, which links a quote to its law."""
    t = Table(records, reqs, classes, cite)
    rows = {"dup": duplication(t), "res": restrictiveness(t), "com": complication(t)}
    tiers = Counter(q.tier for q in reqs)
    return {
        "items": t.items,
        "rows": rows,
        "own": t.owners.rows,
        "n": {
            "items": len(reqs),
            "laws": len(t.items) - len(reqs),
            "CTH": tiers["cth"],
            "local": tiers["local"],
            "councils": len({q.lga for q in reqs if q.lga}),
            **{s: sum(1 for q in reqs if q.jurisdiction == s and q.tier == "state") for s in STATES},
        },
        "year": X.load_counts().year,
    }
