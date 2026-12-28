"""The field naming the rule a reform changed (``changes_rules``, ``removes_rule``; DECISIONS E-170, E-408)."""

from __future__ import annotations

import csv
import json

import pytest
from pydantic import ValidationError

from alicia.menu import exposure as X
from alicia.register.catalogue import default_register_dir, load_records
from alicia.register.requirements import load_requirements
from alicia.register.schema import ChangeRecord

REG = default_register_dir()
SORT = REG.parent / "docs" / "levers_rules_and_changes.csv"


def _record(rid: str) -> dict:
    return json.loads((REG / "records" / f"{rid}.json").read_text("utf-8"))


def test_only_reforms_name_a_rule():
    d = _record("nsw-casino-licence-cap")
    d["changes_rules"] = ["nsw-casino-licence"]
    with pytest.raises(ValidationError):
        ChangeRecord.model_validate(d)
    d = _record("act-whs-2012")
    d["changes_rules"] = ["act-whs-primary-duty", "act-whs-primary-duty"]
    with pytest.raises(ValidationError):
        ChangeRecord.model_validate(d)


def test_a_reform_that_names_its_rule_is_a_change():
    assert X.is_standing("reform", -2, False, True)
    assert not X.is_standing("reform", -2, False, True, names_rule=True)
    assert X.is_standing("requirement", -2, False, True, names_rule=True)


def test_rule_links_name_items_in_the_register():
    records = load_records().records
    known = {r.id for r in records} | {q.id for q in load_requirements().requirements}
    for r in records:
        assert set(r.changes_rules) <= known, r.id


def test_the_sort_is_applied():
    """Each reform the phase 2 sort found removing a rule says so; each reform it linked to a rule in the register
    names one, and so does the 2am limit, whose standing rule was quoted in phase 3."""
    by_id = {r.id: r for r in load_records().records}
    with SORT.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        r = by_id[row["id"]]
        if row["case"] == "removed":
            assert r.removes_rule, r.id
        if row["case"] in ("link", "existing"):
            assert r.changes_rules, r.id
    assert by_id["qld-tafv-2016"].changes_rules == ("qld-liquor-trading-hours",)
