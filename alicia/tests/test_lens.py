"""The Industry lens (beta): its 3 lenses' rows, market figures and maps; and framework marks by market position."""

from __future__ import annotations

import json
import re

import pytest

from alicia.menu import growth, home, lens, lens_rows
from alicia.pipeline import boundaries
from alicia.register import competition as C
from alicia.register.catalogue import load_records
from alicia.register.requirements import load_requirements
from alicia.register.schema import Assessment, DriverMark


def assessment(*marks) -> Assessment:
    ms = [DriverMark.model_validate(m) for m in marks]
    top = max(ms, key=lambda m: abs(m.mark))
    return Assessment.model_validate(
        {
            "summary": "x",
            "marks": [m.model_dump() for m in ms],
            "main_driver": top.driver,
            "reach": "narrow",
            "confidence": "low",
            "assessed_on": "2026-11-07",
        }
    )


def mark(driver, value, **kw):
    return {"driver": driver, "mark": value, "reason": "because"} | kw


def test_each_driver_has_a_column_and_bans_or_caps_also_reach_the_largest_players():
    assert set(C.DRIVER_POSITIONS) == {
        "entry-exit",
        "competition",
        "market-integration",
        "capital",
        "labour",
        "burden",
        "innovation",
        "prices-taxes",
    }
    dm = DriverMark.model_validate
    assert C.positions(dm(mark("entry-exit", -1))) == ("entrants",)
    assert C.positions(dm(mark("entry-exit", -2))) == ("entrants", "dominant")  # an exclusive right shelters incumbents
    assert C.positions(dm(mark("burden", -1))) == ("smaller",)
    assert C.positions(dm(mark("competition", 1))) == ("smaller", "dominant")
    assert C.positions(dm(mark("entry-exit", -1, positions=["smaller"]))) == ("smaller",)  # a growth threshold


def test_a_column_adds_up_its_marks_and_flags_mixed_ones():
    cells = C.effects(assessment(mark("labour", 1), mark("burden", -1), mark("entry-exit", -2)))
    assert cells["smaller"]["effect"] == "mixed" and len(cells["smaller"]["marks"]) == 2
    # The same ±2 entry mark lands with entrants and with monopolies and oligopolies; each cell words it for its own
    # position (DECISIONS E-137).
    same = ("effect", "strength", "marks")
    assert [cells["entrants"][k] for k in same] == [cells["dominant"][k] for k in same]
    assert cells["entrants"]["effect"] == "negative"
    assert cells["entrants"]["phrase"] == "Harder to start up or enter"
    assert cells["dominant"]["phrase"] == "Shelters monopolies and oligopolies from rivals"
    assert cells["smaller"]["phrase"] == C.EFFECT_PHRASES["smaller"]["mixed"]
    assert cells["entrants"]["strength"] == "strong" and cells["smaller"]["strength"] == "weak"


def test_every_requirement_is_assessed_and_agrees_with_the_register_on_the_same_law():
    records = {r.id: r for r in load_records().records}
    reqs = load_requirements().requirements
    assert len(reqs) >= 159 and all(q.assessment.framework == "1.0" for q in reqs)
    for q in reqs:
        for rid in q.records:
            r = records[rid]
            if r.kind == "setting" and r.family == "payroll-tax":  # requirements mirror the payroll tax settings
                assert {(m.driver, m.mark) for m in q.assessment.marks} == {
                    (m.driver, m.mark) for m in r.assessment.marks
                }
                growth_mark = next(m for m in q.assessment.marks if m.driver == "entry-exit")
                assert growth_mark.positions == ("smaller",)
    unmarked = [q.id for q in reqs if not q.assessment.marks]
    assert unmarked and all(
        q.assessment.main_driver is None and q.assessment.summary for q in reqs if not q.assessment.marks
    )


@pytest.fixture(scope="module")
def page():
    return lens.payload(load_records().records)


def test_the_page_carries_every_requirement_and_the_restrictive_laws_with_none(page):
    records = {r.id: r for r in load_records().records}
    reqs = load_requirements().requirements
    assert [s["code"] for s in page["states"]] == ["NSW", "VIC", "QLD", "SA", "WA", "TAS", "NT", "ACT"]
    assert len(page["divisions"]) == 19 and len(page["subdivisions"]) == 86
    assert len(page["map"]["areas"]) == 8 and all(a["path"].startswith("M") for a in page["map"]["areas"])
    ids = [i["id"] for i in page["items"]]
    assert ids[: len(reqs)] == [q.id for q in reqs] and len(set(ids)) == len(ids)
    others = [records[i] for i in ids[len(reqs) :]]
    assert others and all(r.kind == "setting" and r.ended is None for r in others)
    # A setting that a requirement already stands for isn't listed again.
    assert not {r.id for r in others} & {rid for q in reqs for rid in q.records}
    gst = next(i for i in page["items"] if i["id"] == "cth-gst-registration")
    assert gst["b"] == "all" and gst["k"] == "registration" and gst["href"].startswith("https://www.legislation.gov.au")
    counts = page["n"]
    assert counts["CTH"] + counts["local"] + sum(counts[s] for s in lens_rows.STATES) == counts["items"] == len(reqs)


def test_every_row_points_at_items_of_its_own_jurisdiction(page):
    items = page["items"]
    for key, rows in page["rows"].items():
        assert rows, key
        for r in rows:
            for j, ids in r["c"].items():
                # -1 marks a state that shares in a federal rule.
                assert ids and all(i == -1 or items[i]["j"] == j for i in ids), (key, r["t"], j)
            for state, councils in r["l"].items():
                for lga, ids in councils.items():
                    assert ids and all(items[i]["j"] == state and items[i]["lga"] == lga for i in ids), (key, r["t"])
    restricted = [i for r in page["rows"]["res"] for ids in r["c"].values() for i in ids]
    assert {items[i]["k"] for i in restricted} <= lens_rows.RESTRICT


def test_duplication_points_add_up_and_a_shared_job_needs_evidence(page):
    rows = {r["t"]: r for r in page["rows"]["dup"]}
    for r in rows.values():
        assert r["s"] == sum(p[1] for p in r["parts"]) and r["lv"] in {"fs", "sc", "ss", "cc"}
        if r["parts"][0][0].startswith("Each "):  # each state or council writes its own: repeated, not done twice
            assert not r["own"] and not r["cf"]
    # A pair the desk review found to overlap counts as the same job; one it found to split loses a point.
    assert rows["Fertility clinics and embryo research"]["cf"] == 1
    split = [r for r in rows.values() if r["sp"]]
    assert split and all(["A desk review found the two mostly cover different ground", -1] in r["parts"] for r in split)
    assert all("not reviewed" in rows[t]["parts"][0][0] for *_, t, _ in lens_rows.COUNCIL_PAIRS)


def test_bans_are_rated_as_caps_but_gaming_caps_stay_as_coded(page):
    reqs = {q.id: q for q in load_requirements().requirements}
    kinds = {}
    for item in page["items"]:
        if item["id"] in reqs:
            kinds.setdefault(reqs[item["id"]].family, set()).add(item["k"])
    assert set(kinds) >= lens_rows.AS_CAP | lens_rows.AS_PRICE
    assert all(kinds[f] == {"cap"} for f in lens_rows.AS_CAP)
    assert all(kinds[f] == {"price-control"} for f in lens_rows.AS_PRICE)
    gaming = [f for f in kinds if "gaming-machine" in f and f not in lens_rows.AS_CAP]
    assert gaming and all("cap" not in kinds[f] for f in gaming)  # owner decision, E-407


def test_complication_points_apply_only_where_the_review_does(page):
    rows = page["rows"]["com"]
    assert all(set(r["p"]) == {"NAT", *lens_rows.STATES} for r in rows)
    for r in rows:
        for issue in r["iss"]:
            assert issue["tag"] in lens_rows.COMPLICATION and issue["st"] != "addressed"
            for state in lens_rows.STATES if issue["jur"] else ():
                if state not in issue["jur"] and not any(
                    i["tag"] == issue["tag"] and (not i["jur"] or state in i["jur"]) for i in r["iss"]
                ):
                    assert issue["tag"] not in [tag for tag, _ in r["p"][state]], (r["t"], state)


def test_a_state_with_few_rules_reads_as_not_read_rather_than_lightly_regulated():
    counts = dict.fromkeys(lens_rows.STATES, 100) | {"VIC": 49, "ACT": 50}
    assert lens.incomplete(counts) == ["VIC"]


def test_the_page_renders_with_no_placeholders_left_and_is_linked_from_the_home_page(page):
    html = growth.render(lens.PAGE[0], page, lens.PAGE[0], standalone=True)
    # The site build fills in the foot, which links the other pages.
    assert set(re.findall(r"__[A-Z_]+__", html)) == {"__FOOT__"}
    assert "<title>ALICIA Industry lens (beta)</title>" in html
    assert '<a href="industry-lens.html" aria-current="page">Industry lens</a>' in html
    assert '<h1>Industry lens <span class="beta">' in html and 'class="beta-tip"' in html
    json.loads(re.search(r'id="page-data">(.*?)</script>', html, re.S).group(1))
    # Home's picker opens the lens on its default industry and state until the reader chooses others.
    assert 'id="pickGo" href="industry-lens.html#division=H&amp;state=NSW"' in home.routes_html({"industry-lens.html"})


def test_the_page_reads_map_then_table_then_market_charts(page):
    """Owner's design, 23 December 2026 (DECISIONS E-803): 3 lenses over a map, a searchable table below it, and the
    market charts last, hidden until an industry is chosen. No tabs."""
    html = growth.render(lens.PAGE[0], page, lens.PAGE[0], standalone=True)
    markup = html[: html.index('<script type="application/json"')]
    assert re.findall(r'<button type="button" class="lens" data-lens="(\w+)"', markup) == ["dup", "res", "com"]
    order = [markup.index(f'id="{i}"') for i in ("map", "rules-title", "market")]
    assert order == sorted(order)
    assert re.search(r'<section[^>]*id="market"[^>]* hidden', markup)
    assert 'role="tabpanel"' not in markup


def test_the_state_map_is_projected_into_a_1000_wide_frame():
    canberra, sydney, perth = (
        boundaries.albers(149.13, -35.28),
        boundaries.albers(151.21, -33.87),
        boundaries.albers(115.86, -31.95),
    )
    assert perth[0] < canberra[0] < sydney[0] and canberra[1] < sydney[1]  # west to east; Canberra south of Sydney
    square = [[[140, -30], [150, -30], [150, -40], [140, -40], [140, -30]]]
    islet = [[[145, -42], [145.001, -42], [145.001, -42.001], [145, -42]]]
    geo = {
        "features": [
            {
                "properties": {"state_code_2021": "1", "state_name_2021": "New South Wales"},
                "geometry": {"type": "MultiPolygon", "coordinates": [square, islet]},
            }
        ]
    }
    m = boundaries.svg_map(geo, "STE")
    area = m["areas"][0]
    assert (
        m["viewBox"].startswith("0 0 1000 ") and area["abbr"] == "NSW" and area["path"].count("M") == 1
    )  # islet dropped
    stored = json.loads(lens.MAP.read_text("utf-8"))
    assert {a["abbr"] for a in stored["areas"]} == {"NSW", "VIC", "QLD", "SA", "WA", "TAS", "NT", "ACT"}


def test_market_structure_matches_its_sources_recomputed_independently(page):
    import pandas as pd

    m = page["market"]
    assert m["years"][0] == 2007 and len(m["years"]) == len(m["cabee"]["NSW"]["45"][0])
    d = pd.read_parquet(lens.CABEE)
    d = d[(d.industry_level == "class") & d.industry_code.str.fullmatch(r"\d{4}")]
    # Subdivision 45 is food and beverage services; 77 public order; division A's classes start 01 to 05.
    for state, code, start in (
        ("NSW", "45", ("45",)),
        ("QLD", "77", ("77",)),
        ("WA", "A", ("01", "02", "03", "04", "05")),
    ):
        x = d[d.industry_code.str.startswith(start) & (d.geo_code == state) & (d.period == d.period.max())]
        total = x[x.breakdown == ""].groupby("measure").value.sum()
        entry, exit_, sizes, counts = m["cabee"][state][code]
        assert entry[-1] == round(100 * total["entries"] / total["businesses_start"], 1)
        assert exit_[-1] == round(100 * total["exits"] / total["businesses_start"], 1)
        assert counts == [int(total[k]) for k in ("businesses_start", "entries", "exits", "businesses_end")]
        ends = x[(x.breakdown != "") & (x.measure == "businesses_end")].groupby("breakdown").value.sum()
        assert sizes == [int(ends[b]) for b in lens.SIZE_BANDS]
    rates = [v for place in m["cabee"].values() for row in place.values() for v in row[0] + row[1] if v is not None]
    assert rates and min(rates) >= 0
    ai = json.loads(lens.AUS_INDUSTRY.read_text("utf-8"))["tables"]["size_division"]["rows"]
    h = {r["size_band"]: r["sales"] for r in ai if r["anzsic"] == "H" and r["fy"] == m["sizeSalesYear"]}
    assert m["sizeSales"]["H"] == {
        "under20": h["0-4"] + h["5-19"],
        "20-199": h["20-199"],
        "200+": h["200+"],
        "total": h["total"],
    }
    assert "K" not in m["sizeSales"]  # finance and insurance is not in the ABS size table
    rba = json.loads(lens.RBA.read_text("utf-8"))["tables"]["concentration"]["rows"]
    last_h = max(
        (r for r in rba if r["division"] == "H" and r.get("top4_weighted") is not None), key=lambda r: r["fyear"]
    )
    assert m["top4"]["H"]["years"][-1] == last_h["fyear"] and m["top4"]["H"]["weighted"][-1] == round(
        100 * last_h["top4_weighted"], 1
    )


def test_division_and_australian_figures_are_the_sums_of_their_parts(page):
    m = page["market"]["cabee"]
    under = [code for code, (_, division) in page["subdivisions"].items() if division == "H"]
    assert under == ["44", "45"]
    assert m["NSW"]["H"][3] == [sum(m["NSW"][k][3][i] for k in under) for i in range(4)]
    assert m["NSW"]["H"][2] == [sum(m["NSW"][k][2][i] for k in under) for i in range(4)]
    states = [m[g]["H"][3][0] for g in m if g != "AUS"]
    assert m["AUS"]["H"][3][0] == sum(states)


def test_every_requirement_reaches_all_the_classes_its_law_covers():
    reqs = {q.id: q for q in load_requirements().requirements}
    assert not [q.id for q in reqs.values() if any("Calibration" in (r.note or "") for r in q.reach)]
    from alicia.register.requirements import reach_classes

    def classes(i):
        return {c for r in reqs[i].reach for c in reach_classes(r)}

    retail = classes("cth-award-ma000004")
    assert {"4110", "4251", "4260", "4310", "1174"} <= retail  # the award's own definition of general retail
    assert not retail & {"3911", "4000", "4511"}  # vehicles, fuel and food services are excluded (cl 4.2)
    assert {"3011", "3020", "3222"} <= classes("cth-award-ma000020") and "3232" not in classes("cth-award-ma000020")
    assert "3020" in classes("qld-builder-licence") and "3020" not in classes("nsw-builder-licence")
    assert {"4123", "4520", "4511"} <= classes("vic-liquor-licence")


def test_award_coverage_checked_against_the_awards_text_is_sourced_clause_by_clause():
    reqs = {q.id: q for q in load_requirements().requirements}

    def entry(i, cls):
        return next(r for r in reqs[i].reach if cls in r.classes)

    def quoted(i, cls, words):
        return any(words in s.quote for s in entry(i, cls).sources)

    # Mining: exploration is covered only on a lease (cl 4.3(a)(x)); salt and quarrying are excluded (cl 4.3(a))
    assert entry("cth-award-ma000011", "1012").condition and quoted(
        "cth-award-ma000011", "1012", "which is not on a mining lease or tenement"
    )
    assert entry("cth-award-ma000011", "0990").condition and quoted("cth-award-ma000011", "0990", "(vii) salt;")
    # Building: landscaping only with building works (cl 4.3(a)(ii)); electrical and plumbing awards excluded (cl 4.4)
    assert entry("cth-award-ma000020", "3291").condition and quoted("cth-award-ma000020", "3291", "landscaping")
    assert quoted("cth-award-ma000020", "3011", "Plumbing and Fire Sprinklers Award 2020")
    # Pastoral: cotton is a broadacre field crop (cl 4.2(e)), not excluded; horticulture is (cl 4.3)
    assert entry("cth-award-ma000035", "0152").condition and quoted("cth-award-ma000035", "0142", "Wine Industry Award")
    for q in reqs.values():  # every condition on an award cites the clause it rests on
        if q.id.startswith("cth-award-"):
            assert all("cl " in r.condition for r in q.reach if r.condition), q.id


def test_sa4_council_table_adds_up_and_covers_every_council_in_the_register():
    """The SA4-LGA table (DECISIONS E-800) splits each council area's residents over SA4s without loss, has one main
    SA4 per area, and knows every council the register records requirements for."""
    from alicia.pipeline import geo

    t = geo.sa4_lga()
    peopled = t[t.groupby("lga_code")["persons"].transform("sum") > 0]
    # Shares are rounded to 4 places, so a sum over up to 55 areas can be off by a few in the third place.
    assert (peopled.groupby("lga_code")["share_of_lga"].sum().sub(1).abs() < 0.005).all()
    assert (t.groupby("sa4_code")["share_of_sa4"].sum().sub(1).abs() < 0.005).all()
    assert (t.groupby("lga_code")["main_sa4"].sum() == 1).all()
    assert t["sa4_code"].nunique() == 89 and t["lga_code"].nunique() >= 540
    # SA4 codes start with the state's digit, as LGA codes do (Christmas and Cocos Islands carry WA LGA codes but sit
    # in the Other Territories SA4).
    states = t[t["state"] != "OT"]
    assert (states["sa4_code"].str[0] == states["lga_code"].str[0]).all()
    known = set(t["lga_code"])
    assert {q.lga for q in load_requirements().requirements if q.lga} <= known


def test_council_figures_on_the_page_match_data_by_region(page):
    import pandas as pd

    m = page["localMarket"]
    d = pd.read_parquet(lens.REGIONAL)
    d = d[(d.geo_level == "LGA") & (d.measure == "businesses") & (d.geo_code == "31000") & (d.industry_code == "H")]
    assert m["business"]["31000"]["H"] == [int(v) for v in d.sort_values("period")["value"]]
    assert m["businessYears"] == sorted(p.year for p in d["period"])
    councils = page["councils"]
    codes = {c["code"] for cs in councils.values() for c in cs}
    assert {q.lga for q in load_requirements().requirements if q.lga} <= codes
    bne = next(c for c in councils["QLD"] if c["code"] == "31000")
    assert bne["sa4s"] > 1 and bne["sa4Name"].startswith("Brisbane")


def test_regional_figures_sum_the_sa2s_and_cover_every_council_sa4(page):
    """The wider-region card (E-801): SA4 business counts are the sum of their SA2s, and every council area's main SA4
    has modelled labour force estimates, directly or through the combined WA Outback region."""
    import pandas as pd

    r = page["regions"]
    d = pd.read_parquet(lens.REGIONAL)
    d = d[
        (d.geo_level == "SA2")
        & (d.measure == "businesses")
        & (d.industry_code == "H")
        & d.geo_code.str.startswith("305")
    ]
    assert r["business"]["305"]["H"] == int(d[d.period == d.period.max()]["value"].sum())
    for cs in page["councils"].values():
        for c in cs:
            assert r["combined"].get(c["sa4"], c["sa4"]) in r["unemployment"], c
    assert all(0 < x["now"] < 30 and len(x["rate"]) == len(r["years"]) for x in r["unemployment"].values())


def test_council_map_draws_every_council_in_the_picker_and_frames_each_capital():
    """The council map (E-802) has a boundary for every council area the picker offers, and its capital-city box sits
    inside the state's frame."""
    m = lens.council_map()
    for st, cs in lens.councils().items():
        layer = m[st]
        drawn = {code for code, _ in layer["areas"]}
        assert {c["code"] for c in cs} <= drawn, st
        _, _, w, h = (float(x) for x in layer["viewBox"].split())
        x0, y0, x1, y1 = layer["city"]
        assert 0 <= x0 < x1 <= w + 1 and 0 <= y0 < y1 <= h + 1, st
    assert all(path.startswith("M") for _, path in m["QLD"]["areas"])
