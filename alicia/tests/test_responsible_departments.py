"""Which department is responsible for each law (register/responsibility.py, DECISIONS E-803)."""

from __future__ import annotations

import csv

import pytest

from alicia.menu import lens_rows
from alicia.register import responsibility as R
from alicia.register.requirements import load_requirements


@pytest.fixture(scope="module")
def owners():
    """Who is responsible for every law behind the federal and state rules, as the Industry lens works it out:
    (jurisdiction, law, its row in ``Owners.rows`` or None)."""
    found, out = lens_rows.Owners(), []
    for q in load_requirements().requirements:
        if q.tier != "local":
            for x in q.laws:
                k = found.of(q.jurisdiction, x.title, x.register_url, q)
                out.append((q.jurisdiction, x.title, None if k is None else found.rows[k]))
    return out


def test_every_law_outside_the_act_has_someone_responsible(owners):
    """The ACT's register refuses downloads, so its list isn't loaded and the page says so."""
    missing = {(j, law) for j, law, row in owners if row is None and j != "ACT"}
    # Repealed: WA's Firearms Act 2024 replaced it, so the State's current list doesn't have it.
    assert missing <= {("WA", "Firearms Act 1973 (WA)")}
    assert "source" not in R.settings()["jurisdictions"].get("ACT", {})


def test_a_law_shows_a_department_first_and_never_only_a_minister(owners):
    """Owner, 23 December 2026: ministers delegate to their departments."""
    rows = [(j, law, row) for j, law, row in owners if row]
    assert [(j, law) for j, law, row in rows if not row["d"]] == []
    alone = {(j, *ministers) for j, _, row in rows for department, ministers in row.get("x", []) if not department}
    # The NT's list gives this minister no department; the minister shares 4 rules with departments.
    assert alone <= {("NT", "Minister for Essential Services")}


def test_departments_for_ministers_come_from_a_named_official_source():
    for j, s in R.settings()["jurisdictions"].items():
        if "source" not in s:
            continue
        assert {"title", "url", "date", "licence"} <= set(s["source"]), j
        if s.get("departments"):
            assert s["department_sources"] and all(d["url"].startswith("https://") for d in s["department_sources"]), j
        for choice in s.get("choices", []):
            assert choice["why"] and choice["department"] in s["departments"], (j, choice)


def test_the_lists_give_departments_or_ministers_for_each_state():
    with R.ACTS.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert {r["jurisdiction"] for r in rows} == set(lens_rows.STATES) - {"ACT"}
    named = {j: any(r["department"] for r in rows if r["jurisdiction"] == j) for j in {r["jurisdiction"] for r in rows}}
    assert named == {"NSW": False, "VIC": False, "SA": False, "QLD": True, "WA": True, "TAS": True, "NT": True}
    assert all(r["act"] and (r["department"] or r["minister"]) for r in rows)


@pytest.mark.parametrize(
    ("jurisdiction", "law", "department"),
    [
        ("QLD", "Food Act 2006 (Qld)", "Queensland Health"),
        ("TAS", "Work Health and Safety Regulations 2022 (Tas)", "Department of Justice"),  # filed under its Act
    ],
)
def test_a_law_is_found_by_its_name_or_its_act(jurisdiction, law, department):
    found = R.responsible(jurisdiction, law)
    assert found.holders[0].department == department


def test_a_law_no_list_names_has_no_department():
    assert R.responsible("NSW", "Imaginary Goods Act 1999 (NSW)") is None
    assert R.responsible("CTH", "Imaginary Goods Act 1999", "https://www.legislation.gov.au/C1999A09999/latest") is None


def test_a_federal_law_leads_with_the_department_the_register_names():
    url = "https://www.legislation.gov.au/C1901A00006/latest"
    named = ("Department of Industry, Science and Resources",)
    assert [h.department for h in R.responsible("CTH", "Customs Act 1901", url).holders][0] != named[0]
    assert [h.department for h in R.responsible("CTH", "Customs Act 1901", url, named).holders][0] == named[0]


def test_names_are_shortened_for_the_narrow_columns(owners):
    assert R.short_name("Department of Justice") == "Justice"
    assert max(len(row["s"]) for *_, row in owners if row) <= 60
