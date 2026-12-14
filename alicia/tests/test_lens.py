"""The Industry lens (beta): framework marks placed by market position, the page's data, and the state map."""

from __future__ import annotations

import json
import re

from alicia.menu import growth, home, lens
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
    placed = C.placed_marks(assessment(mark("competition", 1)))
    assert placed == [{"driver": "Competition", "mark": 1, "reason": "because", "positions": ["smaller", "dominant"]}]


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


def test_the_page_data_covers_every_class_state_and_law_and_points_at_real_files():
    records = load_records().records
    p = lens.payload(records)
    assert len(p["classes"]) == 506 and [s["code"] for s in p["states"]] == [
        "NSW",
        "VIC",
        "QLD",
        "SA",
        "WA",
        "TAS",
        "NT",
        "ACT",
    ]
    assert [x["id"] for x in p["positions"]] == ["entrants", "smaller", "dominant"]
    assert p["markLabels"]["-2"] == "Major harm" and p["classes"][0]["mark"] == ""
    assert len(p["map"]["areas"]) == 8 and all(a["path"].startswith("M") for a in p["map"]["areas"])
    ids = {r["id"] for r in p["rows"]}
    assert {"nsw-food-business-registration", "cth-gst-registration"} <= ids
    assert not ids & {r.id for r in records if r.ended is not None}  # repealed or replaced items are left out
    assert all((lens.ROOT / r["file"]).exists() for r in p["rows"])
    post = next(r for r in p["rows"] if r["id"] == "cth-postal-reserved-services")
    assert post["marks"][0]["positions"] == ["entrants", "dominant"] and post["framework"]["total"] == -2
    gst = next(r for r in p["rows"] if r["id"] == "cth-gst-registration")
    assert gst["reach"][0]["classes"] == "all" and {tuple(m["positions"]) for m in gst["marks"]} == {("smaller",)}
    mixed = next(
        r for r in p["rows"] if r["type"] == "requirement" and r["framework"].get("total") == 0 and r.get("marks")
    )
    assert "total" in mixed["framework"]  # a total of 0 is kept, not dropped as empty


def test_the_page_renders_with_no_placeholders_left_and_is_linked_from_the_home_page():
    html = growth.render(lens.PAGE[0], lens.payload(load_records().records), lens.PAGE[0], standalone=True)
    assert not re.search(r"__[A-Z_]+__", html) and "<title>ALICIA Industry lens (beta)</title>" in html
    assert '<a href="industry-lens.html" aria-current="page">Industry lens</a>' in html
    assert '<h1>Industry lens <span class="beta">' in html and 'class="beta-tip"' in html
    data = json.loads(re.search(r'id="page-data">(.*?)</script>', html, re.S).group(1))
    assert data["default"] == {"division": "H", "class": "", "state": "NSW"}  # a division first; its classes are tags
    # Home's picker opens the lens on its default industry and state until the reader chooses others.
    assert 'id="pickGo" href="industry-lens.html#division=H&amp;state=NSW"' in home.routes_html({"industry-lens.html"})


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


def test_market_structure_matches_its_sources_recomputed_independently():
    import pandas as pd

    m = lens.market()
    assert m["years"][0] == 2007 and len(m["years"]) == len(m["cabee"]["NSW"]["4511"][0])
    d = pd.read_parquet(lens.CABEE)
    for state, cls in (("NSW", "4511"), ("QLD", "7712"), ("WA", "0142")):
        x = d[(d.industry_level == "class") & (d.industry_code == cls) & (d.geo_code == state)]
        tot = x[(x.breakdown == "") & (x.period == x.period.max())].set_index("measure").value
        entry, exit_, sizes, counts = m["cabee"][state][cls]
        assert entry[-1] == round(100 * tot["entries"] / tot["businesses_start"], 1)
        assert exit_[-1] == round(100 * tot["exits"] / tot["businesses_start"], 1)
        assert counts == [
            int(tot["businesses_start"]),
            int(tot["entries"]),
            int(tot["exits"]),
            int(tot["businesses_end"]),
        ]
        ends = (
            x[(x.breakdown != "") & (x.measure == "businesses_end") & (x.period == x.period.max())]
            .set_index("breakdown")
            .value
        )
        assert sizes == [int(ends[b]) for b in lens.SIZE_BANDS]
    rates = [v for st in m["cabee"].values() for row in st.values() for v in row[0] + row[1] if v is not None]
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


def test_division_figures_are_the_sum_of_their_classes():
    m = lens.market()
    divs = {c["code"]: c["division"] for c in lens.classes()}
    h = m["cabeeDivision"]["NSW"]["H"]
    rows = [v for k, v in m["cabee"]["NSW"].items() if divs[k] == "H"]
    assert h[3][0] == sum(r[3][0] or 0 for r in rows) and h[3][1] == sum(r[3][1] or 0 for r in rows)
    assert h[2] == [sum((r[2] or [0, 0, 0, 0])[i] or 0 for r in rows) for i in range(4)]
    assert h[0][-1] == round(100 * h[3][1] / h[3][0], 1)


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


def test_items_assessed_as_economy_wide_reach_every_industry_on_the_lens():
    p = lens.payload(load_records().records)
    rows = {r["id"]: r for r in p["rows"]}
    assert rows["nsw-insurance-duty"].get("economyWide") and rows["nsw-planning-zoning"].get("economyWide")
    assert not rows["cth-pharmacy-location-rules"].get("economyWide")


def test_the_page_leads_with_the_business_view_and_names_who_administers_each_law():
    # Owner, 14 November 2026 (DECISIONS E-159, replacing the order in E-150): the business's own view first, in
    # tabs: its market, its requirements, who it answers to, then pain points. Still no lede (E-150). The view across
    # states is folded away while comparisons between states are shelved (E-161).
    html = growth.render(lens.PAGE[0], lens.payload(load_records().records), lens.PAGE[0], standalone=True)
    markup = html[: html.index('<script type="application/json"')]
    assert 'class="lede"' not in markup and 'class="toc"' not in markup
    assert re.findall(r'role="tab" id="tab-(\w+)" aria-controls="panel-\1"', markup) == [
        "market",
        "rules",
        "who",
        "pain",
    ]
    panels = dict(
        re.findall(
            r'(?s)<div class="tab-panel" role="tabpanel" id="panel-(\w+)"(.*?)(?=<div class="tab-panel"|<footer)',
            markup,
        )
    )
    inside = {
        "market": ["h-market"],
        "rules": ["h-laws", "h-table"],
        "who": ["h-overlap"],
        "pain": ["h-pain", "h-states"],
    }
    for key, ids in inside.items():
        at = [panels[key].index(f'<h2 id="{i}">') for i in ids]
        assert at == sorted(at), key
    assert '<details class="shelf" id="states-shelf">' in panels["pain"]
    assert " hidden" not in panels["market"].split(">")[0] and " hidden" in panels["pain"].split(">")[0]
    assert "initTabs(document.querySelector('.tabs[role=\"tablist\"]'), { hash: false });" in html
    p = lens.payload(load_records().records)
    rows = {r["id"]: r for r in p["rows"]}
    food = rows["nsw-food-business-registration"]
    assert food["family"] == "food-business-registration" and food["regime"] == "food-safety"
    assert {a["who"] for a in food["admin"]} == {"NSW Food Authority", "Local councils"}
    assert food["overlap"] == {"Licenses, registers or accredits": ["NSW Food Authority", "Local councils"]}
    assert food["stages"] == ["start"]
    assert "overlap" not in rows["cth-gst-registration"]  # no overlap is dropped, not kept as an empty object
    regimes = {g["id"]: g for g in p["regimes"]}
    assert regimes["food-safety"]["issues"] and all(i["pub"] and i["quote"] for i in regimes["food-safety"]["issues"])
    assert all(i["status"] != "addressed" for g in p["regimes"] for i in g.get("issues", []))
    logged = json.loads((lens.default_register_dir() / "requirement-gaps.json").read_text("utf-8"))["gaps"]
    assert p["gaps"] and all(p["gaps"][g["family"]][g["jurisdiction"]] == g["status"] for g in logged)
    assert set(p["businessFacing"]) < set(p["functions"])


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


def test_council_figures_on_the_page_match_data_by_region():
    import pandas as pd

    m = lens.local_market()
    d = pd.read_parquet(lens.REGIONAL)
    d = d[(d.geo_level == "LGA") & (d.measure == "businesses") & (d.geo_code == "31000") & (d.industry_code == "H")]
    assert m["business"]["31000"]["H"] == [int(v) for v in d.sort_values("period")["value"]]
    assert m["businessYears"] == sorted(p.year for p in d["period"])
    councils = lens.councils()
    codes = {c["code"] for cs in councils.values() for c in cs}
    assert {q.lga for q in load_requirements().requirements if q.lga} <= codes
    bne = next(c for c in councils["QLD"] if c["code"] == "31000")
    assert bne["sa4s"] > 1 and bne["sa4Name"].startswith("Brisbane")


def test_regional_figures_sum_the_sa2s_and_cover_every_council_sa4():
    """The wider-region card (E-801): SA4 business counts are the sum of their SA2s, and every council area's main SA4
    has modelled labour force estimates, directly or through the combined WA Outback region."""
    import pandas as pd

    r = lens.regions()
    d = pd.read_parquet(lens.REGIONAL)
    d = d[
        (d.geo_level == "SA2")
        & (d.measure == "businesses")
        & (d.industry_code == "H")
        & d.geo_code.str.startswith("305")
    ]
    assert r["business"]["305"]["H"] == [int(v) for v in d.groupby("period")["value"].sum()]
    for cs in lens.councils().values():
        for c in cs:
            assert r["lfRegion"].get(c["sa4"], c["sa4"]) in r["lf"], c
    assert all(0 < x["now"][1] < 30 for x in r["lf"].values())


def test_council_map_draws_every_council_in_the_picker_and_frames_each_capital():
    """The council map (E-802) has a boundary for every council area the picker offers, and its capital-city box sits
    inside the state's frame."""
    m = lens.council_map()
    for st, cs in lens.councils().items():
        layer = m["states"][st]
        drawn = {code for code, _ in layer["areas"]}
        assert {c["code"] for c in cs} <= drawn, st
        _, _, w, h = (float(x) for x in layer["viewBox"].split())
        x0, y0, x1, y1 = layer["city"]
        assert 0 <= x0 < x1 <= w + 1 and 0 <= y0 < y1 <= h + 1, st
    assert all(path.startswith("M") for _, path in m["states"]["QLD"]["areas"])
