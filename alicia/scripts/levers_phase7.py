"""Phase 7 of the levers re-evaluation (DECISIONS E-405): proposed rule coding for the phase 6 items, the impact
class each gets from its marks and would get once coded, and the owner's spot-check sheet.

Writes docs/review/levers_phase7_classes.csv, docs/review/rule_coding_proposals_levers.json (for the website
session, which owns rule-coding.json) and docs/review/levers_spot_check.csv. Run from alicia/:
    uv run python scripts/levers_phase7.py
"""

import csv
import json
from pathlib import Path

from alicia.menu import exposure as X
from alicia.register import severity as S
from alicia.register.schema import ChangeRecord

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "regulation-register"
OUT = ROOT / "docs" / "review"

P = {}


def put(ids, kind, when, bound, note):
    for i in ids if isinstance(ids, (list, tuple)) else [ids]:
        P[i] = (kind, when, bound, note)


put("nsw-casino-licence-cap", "cap", "entry", "all", "No more than 2 casino licences (s 6(1))")
put(
    "nsw-lottery-exclusivity",
    "cap",
    "entry",
    "all",
    "An exclusive operator licence bars others during its exclusivity period (s 18)",
)
put(
    "nsw-totalizator-exclusivity",
    "cap",
    "entry",
    "some",
    "Only the TAB may run an off-course totalizator during the exclusivity period (s 14); bookmakers are not bound",
)
put(
    "qld-wagering-exclusivity",
    "cap",
    "entry",
    "some",
    "Only UBET may be granted race and sports wagering licences until 2044 (ss 4, 22)",
)
put("qld-lottery-exclusivity", "cap", "entry", "all", "The corporation's lottery licence may be exclusive (s 237)")
put(
    "qld-gaming-machine-numbers-cap",
    "cap",
    "entry",
    "some",
    "Machines in a venue capped at the prescribed maximum (s 55(4))",
)
put(
    "cth-qantas-ownership-limits",
    "cap",
    "operating",
    "some",
    "Foreign ownership of one company capped at 49% (s 7(1)(a))",
)
put(
    "cth-financial-sector-ownership-limit",
    "cap",
    "operating",
    "some",
    "Stakes above 20% need the Treasurer's approval (s 11)",
)
put(
    "sa-wagering-exclusivity",
    "cap",
    "entry",
    "some",
    "One comprehensive betting licence, exclusive by agreement (ss 7(2), 12(9))",
)
put(
    "tas-totalizator-exclusivity",
    "cap",
    "entry",
    "some",
    "One totalizator endorsement (s 76ZEC(1)); bookmakers are not bound",
)
put("act-totalisator-exclusivity", "cap", "entry", "some", "One totalisator licence (s 12)")
put("nt-totalisator-exclusivity", "cap", "entry", "some", "A licence may be exclusive (s 21)")
put(
    "nsw-gaming-machine-numbers-cap", "cap", "entry", "some", "State cap of 99,000 and venue thresholds (ss 10, 14, 32)"
)
put("sa-gaming-machine-numbers-cap", "cap", "entry", "some", "40 machines a licence (s 16(3))")
put(
    "tas-gaming-machine-numbers-cap",
    "cap",
    "entry",
    "some",
    "40 a club, 30 a hotel, 2,350 in the State (ss 101B, 101C)",
)
put("act-gaming-machine-numbers-cap", "cap", "entry", "some", "The certificate's maximum (s 25)")
put("nt-gaming-machine-numbers-cap", "cap", "entry", "some", "The maximum for the venue's category (s 41(5))")
put("sa-casino-licence-cap", "cap", "entry", "all", "One casino licence (s 7)")
put("act-casino-licence-cap", "cap", "entry", "all", "One casino licence (s 20(1))")
put("tas-high-roller-casino-licence-cap", "cap", "entry", "some", "One high-roller licence in each region (s 13B(3))")
for i, n in [
    ("qld-electricity-notified-prices", "Notified prices for standard contract customers (s 91A)"),
    ("tas-electricity-standing-offer-prices", "Maximum standing offer prices (ss 40, 40AA)"),
    ("nt-electricity-pricing-order", "Electricity pricing order (s 44)"),
    ("wa-synergy-regulated-tariffs", "Synergy's charges set in by-laws (by-law 4)"),
]:
    # Bound "all": every retailer selling to the regulated customers must keep to the prices. Owner's spot check,
    # 14 December 2026 (E-407): these stay Major, narrow.
    put(i, "price-control", "operating", "all", n)
for i in [
    "nsw-taxi-fares-order",
    "qld-taxi-maximum-fares",
    "sa-taxi-maximum-fares",
    "wa-taxi-maximum-fares",
    "tas-taxi-fare-order",
    "act-taxi-fares",
    "nt-taxi-maximum-fares",
]:
    put(i, "price-control", "operating", "some", "Maximum taxi fares; booked rideshare trips are not bound")
put(
    "wa-fuel-price-commitment",
    "standard",
    "operating",
    "all",
    "Each day's price notified in advance and held for the day (reg 3)",
)
put("wa-poker-machine-ban", "cap", "entry", "some", "Poker machines unlawful outside the licensed casino (s 85(1))")
for i in ["sa-lotteries-commission-monopoly", "wa-lotterywest-monopoly", "wa-rwwa-wagering-monopoly"]:
    put(i, "cap", "entry", "some", "Statutory monopoly held by a State body")
put(
    "wa-synergy-small-customer-franchise",
    "cap",
    "entry",
    "some",
    "Only Synergy may supply small customers on the main grid (s 54(2))",
)
for i in [
    "nsw-accident-towing-fee-caps",
    "qld-towing-fee-caps",
    "wa-private-property-towing-fee-caps",
    "sa-accident-towing-fee-scale",
]:
    put(i, "price-control", "operating", "some", "Capped towing fees where the owner does not choose the operator")
put(
    "sa-prices-act-price-fixing",
    "price-control",
    "operating",
    "some",
    "General maximum price power, in use for accident towing (ss 19, 21, 25)",
)
for i in [
    "qld-gas-notified-prices-power",
    "sa-gas-price-determination-power",
    "wa-petroleum-maximum-price-power",
    "act-fuel-price-determination-power",
]:
    put(i, "price-control", "operating", "some", "Reserve power to fix prices; use today not checked")
put("nsw-rice-vesting", "cap", "entry", "some", "Exports only by an approved buyer, which may be exclusive (s 51A)")
put(
    "nsw-workers-comp-health-provider-fees",
    "price-control",
    "operating",
    "some",
    "Maximum fees for reports, medico-legal services and appearances (ss 114, 339)",
)
put(
    "sa-return-to-work-scales-of-charges",
    "price-control",
    "operating",
    "some",
    "Scales of charges for services to injured workers (ss 28, 33)",
)
put(
    "act-workers-comp-premium-maximum-rates",
    "price-control",
    "operating",
    "some",
    "Premiums capped at prescribed maximum rates (s 176)",
)
# Water prices: the regulated utility is the only supplier, so bound "all". Owner's spot check, 14 December 2026
# (E-407): IPART water prices are Major, narrow.
for i, n in [
    ("nsw-ipart-water-price-determinations", "IPART maximum prices for government monopoly services (s 18)"),
    ("sa-escosa-water-price-determinations", "Price determinations for retail water and sewerage services (s 35)"),
    ("tas-water-price-determinations", "Regulator's price determinations (ss 65, 66, 68)"),
    ("act-icrc-water-price-directions", "ICRC price directions for regulated water and sewerage services (pt 3)"),
    ("nt-water-pricing-orders", "Pricing orders for water and sewerage services (s 60)"),
    ("wa-water-service-charges", "Water service charges set by regulation (ss 123, 124)"),
]:
    put(i, "price-control", "operating", "all", n)

# Not coded, on the owner's spot check (14 December 2026, E-407): the owner judged these Minor, but any cap coding
# scores high and would lift them to Major, narrow. They keep their class from marks until severity can tell a cap
# on machines per venue from a cap on the number of firms.
HOLD = {
    **{f"{j}-gaming-machine-numbers-cap": "Owner: Minor" for j in ("nsw", "qld", "sa", "tas", "nt", "act")},
    "tas-high-roller-casino-licence-cap": "Owner: Minor",
}
for i in HOLD:
    P.pop(i, None)

GAMING = (
    "Class rises to Major, narrow if coded as a cap at entry",
    "Marks give -1 (entry-exit) against -3 for one-licence casino caps. Is -1 too light for a hard cap on "
    "machine numbers?",
)
ELEC = (
    "Class falls to Minor if coded as a price control on some businesses",
    "Marks give -2. Coding as a price control reaching some retailers drops it to Minor. Is the drop right, or "
    "should the marks or the bound change?",
)
SPOT = {
    **{f"{j}-gaming-machine-numbers-cap": GAMING for j in ("nsw", "qld", "sa", "tas", "nt", "act")},
    "tas-high-roller-casino-licence-cap": (
        "Class rises to Major, narrow if coded as a cap at entry",
        "Marks give -1 against -3 for other casino caps. Should it be marked like them?",
    ),
    "cth-qantas-ownership-limits": (
        "Class rises to Major, narrow if coded as a cap",
        "Foreign ownership limit marked -1 (capital). Is a cap on one firm's ownership a "
        "Major restriction, or is Minor right?",
    ),
    **{
        i: ELEC
        for i in (
            "qld-electricity-notified-prices",
            "nt-electricity-pricing-order",
            "tas-electricity-standing-offer-prices",
            "wa-synergy-regulated-tariffs",
        )
    },
    "wa-fuel-price-commitment": (
        "Class falls to Minor if coded as a standard",
        "Marked -2 (competition, burden) at low confidence. Does the 24-hour price hold "
        "dampen competition enough to keep it Major?",
    ),
    "wa-synergy-small-customer-franchise": (
        "Lowest total of the phase 6 items (-5)",
        "Legal monopoly on small electricity customers. Are the marks and the Major, narrow class right?",
    ),
    "nsw-rice-vesting": (
        "Major, narrow; single export licence",
        "Is -3 right for vesting with a single export licence?",
    ),
    "wa-poker-machine-ban": (
        "Major, narrow; one of a kind",
        "WA bans poker machines outside the casino. Marked -3 like a monopoly. Right, given the harm-reduction aim?",
    ),
    "nsw-casino-licence-cap": ("Major, narrow; sample of the casino caps", "Is -3 right for a casino licence cap?"),
    "qld-wagering-exclusivity": (
        "Major, narrow; sample of the wagering exclusivities",
        "Is -3 right for an exclusive wagering licence?",
    ),
    "nsw-lottery-exclusivity": (
        "Major, narrow; sample of the lottery exclusivities",
        "Is -3 right for an exclusive lottery licence?",
    ),
    "cth-financial-sector-ownership-limit": (
        "Major, narrow; Cth ownership limit",
        "Marked -2. Is a 20% shareholding limit Major, when Qantas is Minor?",
    ),
    "nsw-ipart-water-price-determinations": (
        "Marks add to zero, so not classed",
        "Independent price review marked +1 against -1 burden. Should a monopoly price review be classed at all?",
    ),
    "cth-media-ownership-limits": (
        "Marks add to zero, so not classed",
        "Marked +1 competition, -1 capital. Do the media ownership limits net out, or should they be negative?",
    ),
}


def main():
    recs = {}
    for p in sorted((R / "records").glob("*.json")):
        d = json.loads(p.read_text())
        recs[d["id"]] = d
    p6 = sorted(i for i, d in recs.items() if "phase 6" in (d["review"].get("notes") or ""))
    coded = json.loads((R / "rule-coding.json").read_text())
    counts = X.load_counts()
    rows = []
    for i in p6:
        d = recs[i]
        pairs = X.record_pairs(ChangeRecord.model_validate(d))
        total = sum(m["mark"] for m in d["assessment"]["marks"])
        e0 = X.measure(pairs, d["jurisdiction"], counts, partial=False)
        c0, _ = X.impact_class(total, e0, None)
        pc = P.get(i)
        if pc:
            sev = S.score(pc[0], pc[1], pc[2], note=pc[3])
            e1 = X.measure(pairs, d["jurisdiction"], counts, partial=sev["bound"] == "some")
            c1, _ = X.impact_class(total, e1, sev)
        else:
            sev, c1 = None, c0
        rows.append(
            {
                "record": i,
                "jurisdiction": d["jurisdiction"],
                "title": d["title"],
                "total": total,
                "marks": "; ".join(f"{m['driver']} {m['mark']:+d}" for m in d["assessment"]["marks"]),
                "confidence": d["assessment"]["confidence"],
                "share": e0["share"],
                "class_from_marks": X.CLASSES.get(c0, ""),
                "proposed_kind": pc[0] if pc else "",
                "proposed_when": pc[1] if pc else "",
                "proposed_bound": pc[2] if pc else "",
                "severity": f"{sev['score']} ({sev['band']})" if sev else "",
                "class_if_coded": X.CLASSES.get(c1, ""),
                "note": pc[3]
                if pc
                else HOLD.get(i)
                and f"Not coded: {HOLD[i]} (spot check, E-407)"
                or "Marks add to zero or more: not classed, so no coding needed",
            }
        )
    with open(OUT / "levers_phase7_classes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    prop = {
        i: {"kind": k, "when": wh, "bound": b, "note": n}
        for i, (k, wh, b, n) in P.items()
        if i in recs and i not in coded
    }
    (OUT / "rule_coding_proposals_levers.json").write_text(json.dumps(prop, indent=2, ensure_ascii=False) + "\n")
    by_id = {r["record"]: r for r in rows}
    owner = {}
    if (OUT / "levers_spot_check.csv").exists():
        with open(OUT / "levers_spot_check.csv", newline="") as f:
            owner = {r["record"]: r for r in csv.DictReader(f) if r.get("record")}
    with open(OUT / "levers_spot_check.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "n",
                "record",
                "jurisdiction",
                "title",
                "marks",
                "total",
                "confidence",
                "class_from_marks",
                "class_if_coded",
                "why_sampled",
                "question",
                "owner_verdict",
                "owner_note",
            ]
        )
        for n, (i, (why, q)) in enumerate(SPOT.items(), 1):
            r = by_id[i]
            w.writerow(
                [
                    n,
                    i,
                    r["jurisdiction"],
                    r["title"],
                    r["marks"],
                    r["total"],
                    r["confidence"],
                    r["class_from_marks"] or "not classed",
                    r["class_if_coded"] or "not classed",
                    why,
                    q,
                    owner.get(i, {}).get("owner_verdict", ""),
                    owner.get(i, {}).get("owner_note", ""),
                ]
            )
    changed = [r["record"] for r in rows if r["class_from_marks"] != r["class_if_coded"]]
    print(
        f"{len(rows)} items; {len(prop)} proposals; {len(changed)} change class when coded; {len(SPOT)} to spot check"
    )


if __name__ == "__main__":
    main()
