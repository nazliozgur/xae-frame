"""The fictional decision service, checked from outside."""
from dataclasses import replace
from datetime import date

import pytest

from src.claims.audit import audit, clear, measure_faults, service_with
from src.claims.decision_service import FAULTS
from src.claims.engine import PLAN, Claim, choose_exception, decide, find_reasons
from src.claims.synthetic import add_provision_fields, make_claims
from src.core.audit import DOES_NOT_HOLD, HOLDS, NOT_ENOUGH

BASE = Claim("P1", date(2026, 9, 1), date(2026, 3, 1), False, "Ayakta tedavi", "Uzman muayenesi", 12000, True, 0,
             PLAN["Ayakta tedavi"][4], institution="K-101")
CLEAN = service_with(frozenset())


def with_fault(name):
    return service_with(frozenset({name}))


def test_narrower_exception_wins_and_the_other_one_is_listed():
    chosen, eliminated, undecided = choose_exception(BASE)
    assert (chosen.id, undecided) == ("IST-02", False)
    assert eliminated == [("IST-01", "Daha dar kapsamlı istisna var")]
    assert decide(BASE).payable == 10800


def test_exception_outside_its_dates_is_dropped():
    assert choose_exception(replace(BASE, service_date=date(2026, 5, 1)))[0].id == "IST-01"


def test_same_scope_is_decided_by_the_priority_number():
    chosen, eliminated, _ = choose_exception(replace(BASE, coverage="Görüntüleme", institution="K-201"))
    assert chosen.id == "IST-04" and ("IST-05", "Öncelik numarası daha büyük") in eliminated


def test_tie_is_not_guessed():
    c = replace(BASE, institution="K-301")
    assert decide(c).undecided and decide(c).outcome == "Uzman incelemesi"
    a = audit(c, CLEAN)
    assert (a.result, a.difference) == (NOT_ENOUGH, 0.0)


def test_institution_counts_as_in_network_from_its_first_day():
    c = replace(BASE, institution="K-102", product="TSS")
    assert decide(replace(c, service_date=date(2026, 6, 30))).copay_rate == 0.40
    assert decide(replace(c, service_date=date(2026, 7, 1))).copay_rate == 0.0


def test_example_from_the_design_notes():
    """15,000 asked, 12,000 left, personal share 25%, copay 10% on what is left."""
    d = decide(replace(BASE, amount=15000, used=18000, personal="ek katılım", personal_rate=0.25))
    assert (d.eligible, d.over_limit, d.personal_share, d.copay, d.payable) == (12000, 3000, 3000, 3900, 8100)


def test_parent_limit_is_the_tighter_one():
    assert decide(replace(BASE, parent_used=55000)).eligible == 5000
    assert [r.code for r in find_reasons(replace(BASE, parent_used=60000))] == ["limit"]


CASES = {
    "wrong_exception": (BASE, 10200 - 10800),
    "network_date": (replace(BASE, institution="K-202"), 9600 - 7200),
    "product": (replace(BASE, institution="K-102"), 12000 - 10200),
    "parent_limit": (replace(BASE, parent_used=55000), 10800 - 4500),
    "added_rates": (replace(BASE, personal="ek katılım", personal_rate=0.25), 7800 - 8100),
    "cancelled_stays": (replace(BASE, events=("provizyon", "iptal")), 0),
    "update_twice": (replace(BASE, events=("provizyon", "güncelleme")), 0),
    "query_differs": (BASE, 0),
    "wrong_reason": (replace(BASE, documents=()), 0),
}


@pytest.mark.parametrize("fault", FAULTS)
def test_each_fault_is_found_with_the_right_amount(fault):
    claim, difference = CASES[fault]
    assert audit(claim, CLEAN).result == HOLDS
    a = audit(claim, with_fault(fault))
    assert (a.result, a.difference) == (DOES_NOT_HOLD, difference)


def test_true_reason_with_an_overlooked_second_one_does_not_hold():
    c = replace(BASE, documents=(), parent_used=60000)
    a = audit(c, with_fault("parent_limit"))
    assert a.stated["reason"] == "belge"
    assert [(k.name, k.result) for k in a.checks][1] == ("reason", DOES_NOT_HOLD)


def test_clearing_a_reason_removes_that_reason():
    for c in add_provision_fields(make_claims(3000, 5)):
        for r in find_reasons(c):
            assert r.code not in [x.code for x in find_reasons(clear(c, r.code))], (c.id, r.code)


def test_numbers_in_the_readme():
    m = measure_faults(add_provision_fields(make_claims()))
    assert m["none"] == {"affected": 0, "found": 0, "missed": 0, "not_enough_evidence": 477, "hidden": 0}
    assert {k: (v["affected"], v["found"], v["missed"]) for k, v in m.items() if k != "none"} == {
        "wrong_exception": (1321, 844, 0), "network_date": (1045, 1045, 0), "product": (280, 280, 0),
        "parent_limit": (615, 611, 1), "added_rates": (203, 180, 0), "cancelled_stays": (530, 484, 0),
        "update_twice": (759, 706, 0), "query_differs": (1321, 1321, 0), "wrong_reason": (3747, 3747, 0)}
