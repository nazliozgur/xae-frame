"""The fictional decision service, checked from outside."""
from dataclasses import replace
from datetime import date

import pytest

from src.claims.audit import audit, clear, measure_faults, service_with
from src.claims.decision_service import FAULTS
from src.claims.engine import PLAN, Claim, choose_exception, decide, find_reasons
from src.claims.rules import RULES
from src.claims.synthetic import add_provision_fields, make_claims
from src.core.audit import DOES_NOT_HOLD, HOLDS, NOT_ENOUGH, RIGHT, WRONGLY_BLOCKED, WRONGLY_PASSED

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
    "waiting_ignored": (replace(BASE, coverage="Fizik tedavi", documents=PLAN["Fizik tedavi"][4], first_year=True,
                                service_date=date(2026, 7, 1)), 10800),
    "exclusion_ignored": (replace(BASE, excluded=True), 10800),
    "duplicate_ignored": (replace(BASE, duplicate=True), 10800),
    "over_limit_denied": (replace(BASE, used=25000), -4500),   # 5,000 left of 12,000, 10% copay
}


@pytest.mark.parametrize("fault", FAULTS)
def test_each_fault_is_found_with_the_right_amount(fault):
    claim, difference = CASES[fault]
    assert audit(claim, CLEAN).result == HOLDS
    a = audit(claim, with_fault(fault))
    assert (a.result, a.difference) == (DOES_NOT_HOLD, difference)


@pytest.mark.parametrize("fault, want", [
    ("waiting_ignored", WRONGLY_PASSED), ("exclusion_ignored", WRONGLY_PASSED), ("duplicate_ignored", WRONGLY_PASSED),
    ("over_limit_denied", WRONGLY_BLOCKED), ("added_rates", RIGHT), ("wrong_reason", RIGHT)])
def test_a_wrong_approval_a_wrong_denial_and_a_wrong_amount_are_three_things(fault, want):
    claim, _ = CASES[fault]
    assert audit(claim, CLEAN).outcome == RIGHT
    assert audit(claim, with_fault(fault)).outcome == want


def test_a_wrong_denial_is_found_even_if_the_amount_cannot_be_worked_out():
    """Two exceptions tie, so the amount is unknown. The rules still say that the claim should not be denied."""
    c = replace(BASE, institution="K-301", used=25000)
    assert (audit(c, CLEAN).result, audit(c, CLEAN).outcome) == (NOT_ENOUGH, RIGHT)
    a = audit(c, with_fault("over_limit_denied"))
    assert (a.result, a.outcome, a.amount_known, a.difference) == (DOES_NOT_HOLD, WRONGLY_BLOCKED, False, 0.0)


def test_a_wrong_approval_is_not_named_without_the_rule_behind_it():
    claim, _ = CASES["duplicate_ignored"]
    a = audit(claim, with_fault("duplicate_ignored"), without("KURAL-06"))
    assert (a.result, a.outcome) == (NOT_ENOUGH, NOT_ENOUGH)


def test_a_wrong_denial_is_not_named_if_a_denial_rule_is_missing():
    """The missing rule might be the one that denies the claim. So neither the denial nor the amount is called wrong."""
    claim, _ = CASES["over_limit_denied"]
    a = audit(claim, with_fault("over_limit_denied"), without("KURAL-06"))
    assert (a.checks[0].result, a.outcome, a.difference) == (NOT_ENOUGH, NOT_ENOUGH, 0.0)


def test_a_rate_that_is_one_point_off_is_found_when_no_amount_shows_it():
    """The provision was cancelled, so the amount is zero with either rate."""
    c = replace(BASE, events=("provizyon", "iptal"))
    a = audit(c, lambda claim, channel: {**CLEAN(claim, channel), "rate": 0.11})
    assert a.checks[0].evidence == (("rate", 0.11, 0.10),)


def test_true_reason_with_an_overlooked_second_one_does_not_hold():
    c = replace(BASE, documents=(), parent_used=60000)
    a = audit(c, with_fault("parent_limit"))
    assert a.stated["reason"] == "belge"
    assert [(k.name, k.result) for k in a.checks][1] == ("reason", DOES_NOT_HOLD)


def test_a_right_denial_with_a_reason_the_rules_do_not_give_does_not_hold():
    """A document is missing, so the denial is right. The service names the limit, but 5,000 of it is left."""
    a = audit(replace(BASE, used=25000, documents=()), with_fault("over_limit_denied"))
    assert (a.stated["reason"], a.outcome, a.checks[0].result, a.result) == ("limit", RIGHT, HOLDS, DOES_NOT_HOLD)


def test_clearing_a_reason_removes_that_reason():
    for c in add_provision_fields(make_claims(3000, 5)):
        for r in find_reasons(c):
            assert r.code not in [x.code for x in find_reasons(clear(c, r.code))], (c.id, r.code)


def test_numbers_in_the_readme():
    m = measure_faults(add_provision_fields(make_claims()))
    assert {k: v for k, v in m["none"].items() if not isinstance(v, dict)} == {"affected": 0, "found": 0, "missed": 0, "not_enough_evidence": 477, "hidden": 0}
    assert {k: (v["affected"], v["found"], v["missed"]) for k, v in m.items() if k != "none"} == {
        "wrong_exception": (1321, 844, 0), "network_date": (1045, 1045, 0), "product": (280, 280, 0),
        "parent_limit": (615, 611, 1), "added_rates": (203, 180, 0), "cancelled_stays": (530, 484, 0),
        "update_twice": (759, 706, 0), "query_differs": (1321, 1321, 0), "wrong_reason": (3747, 3747, 0),
        "waiting_ignored": (544, 530, 14), "exclusion_ignored": (276, 265, 11), "duplicate_ignored": (151, 151, 0),
        "over_limit_denied": (881, 881, 0)}


def test_wrong_approvals_and_wrong_denials_in_the_readme():
    claims = add_provision_fields(make_claims())
    m = measure_faults(claims)
    count = lambda way: {k: v[way]["real"] for k, v in m.items() if v[way]["real"]}  # noqa: E731
    assert count(WRONGLY_PASSED) == {"parent_limit": 304, "waiting_ignored": 401, "exclusion_ignored": 190, "duplicate_ignored": 123}
    assert count(WRONGLY_BLOCKED) == {"over_limit_denied": 681}
    for way in (WRONGLY_PASSED, WRONGLY_BLOCKED):
        assert all(v[way]["found"] == v[way]["real"] and v[way]["false_alarm"] == 0 for v in m.values())


def test_a_decision_is_only_missed_if_three_reasons_deny_it():
    """The check removes one stated reason. If the service overlooks one of three, another one still denies the claim."""
    for c in add_provision_fields(make_claims()):
        for f in ("waiting_ignored", "exclusion_ignored", "parent_limit"):
            if with_fault(f)(c, "provizyon") != CLEAN(c, "provizyon") and audit(c, with_fault(f)).result == HOLDS:
                assert len(find_reasons(c)) >= 3, (c.id, f)


def without(*ids):
    return [r for r in RULES if r.id not in ids]


def test_every_check_shows_its_rules():
    for c in add_provision_fields(make_claims(1500, 5)):
        for k in audit(c, with_fault("wrong_reason")).checks:
            assert k.basis and not k.no_basis, (c.id, k)


def test_the_finding_names_the_rule_it_broke():
    a = audit(replace(BASE, parent_used=55000), with_fault("parent_limit"))
    assert "KURAL-05" in [b.id for b in a.checks[0].basis]


@pytest.mark.parametrize("rule", [r.id for r in RULES])
def test_removing_a_rule_never_leaves_a_result_that_rests_on_it(rule):
    changed = 0
    for i, c in enumerate(add_provision_fields(make_claims(1500, 5))):
        service = with_fault(list(FAULTS)[i % len(FAULTS)])
        full, less = audit(c, service), audit(c, service, without(rule))
        for before, after in zip(full.checks, less.checks):
            assert rule not in [b.id for b in after.basis]
            if rule in after.no_basis and not after.evidence:
                assert after.result == NOT_ENOUGH
            changed += before.result != after.result
    assert changed


def test_a_clean_decision_is_not_confirmed_without_the_limit_rule():
    assert audit(BASE, CLEAN).result == HOLDS
    a = audit(BASE, CLEAN, without("KURAL-05"))
    assert (a.result, a.checks[0].no_basis, a.difference) == (NOT_ENOUGH, ("KURAL-05",), 0.0)


def test_an_amount_difference_is_not_reported_if_a_rule_behind_the_amount_is_missing():
    a = audit(BASE, with_fault("wrong_exception"), without("KURAL-05"))
    assert a.result == DOES_NOT_HOLD           # the exception itself is still wrong
    assert [e[0] for e in a.checks[0].evidence] == ["exception", "rate"]
    assert a.difference == 0.0


def test_a_decision_from_before_the_rules_is_not_judged_with_them():
    c = replace(BASE, service_date=date(2025, 9, 1), policy_start=date(2025, 3, 1))
    assert audit(c, CLEAN).result == NOT_ENOUGH


def test_each_denial_reason_has_a_rule():
    from src.claims.rules import DENIAL
    assert {r.code for c in make_claims(3000, 5) for r in find_reasons(c)} == set(DENIAL)
    assert set(DENIAL.values()) <= {r.id for r in RULES}


def test_an_amount_is_known_only_with_every_rule_behind_it():
    assert audit(BASE, CLEAN).amount_known
    assert not audit(BASE, with_fault("wrong_exception"), without("KURAL-05")).amount_known
    assert audit(BASE, CLEAN, without("KURAL-13")).amount_known
    assert not audit(replace(BASE, institution="K-301"), CLEAN).amount_known   # two exceptions tie


# A decision system that answers badly or not at all
def answers(change):
    return lambda c, channel: change(CLEAN(c, channel))


@pytest.mark.parametrize("change, problem", [
    (lambda d: {k: v for k, v in d.items() if k != "blocked"}, "blocked"),
    (lambda d: {**d, "blocked": 0}, "blocked"),
    (lambda d: {**d, "payable": "10800"}, "payable"),
    (lambda d: {**d, "payable": float("nan")}, "payable"),
    (lambda d: {"blocked": True, "payable": 0.0, "limit_drawn": 0.0}, "reason"),
    (lambda d: {}, "blocked"),
    (lambda d: None, "answer"),
])
def test_an_answer_that_cannot_be_read_is_never_confirmed(change, problem):
    a = audit(BASE, answers(change))
    assert a.result != HOLDS and problem in a.problems


def test_a_reason_the_list_does_not_have_is_named_and_proves_nothing_by_itself():
    c = replace(BASE, documents=())                       # the denial is right
    a = audit(c, answers(lambda d: {**d, "reason": "UNKNOWN"}))
    assert (a.result, a.outcome, a.problems) == (NOT_ENOUGH, RIGHT, ("reason",))


def test_a_known_contradiction_is_kept_when_another_field_is_missing():
    a = audit(BASE, answers(lambda d: {"blocked": False, "payable": 5.0}))
    assert a.result == DOES_NOT_HOLD
    assert ("payable", 5.0, 10800) in a.checks[0].evidence


@pytest.mark.parametrize("error", [TimeoutError, ConnectionError, PermissionError])
def test_a_system_that_does_not_answer_gives_no_evidence_and_does_not_stop_the_next_case(error):
    def down(c, channel):
        if c.id == "P1":
            raise error
        return CLEAN(c, channel)
    first, second = (audit(c, down) for c in (BASE, replace(BASE, id="P2")))
    assert (first.result, first.outcome, first.amount_known, first.problems) == (NOT_ENOUGH, NOT_ENOUGH, False, (error.__name__,))
    assert second.result == HOLDS and second.problems == ()


def test_reasons_the_system_did_not_state_are_named_without_changing_the_result():
    """Waiting period and a missing document. The stated reason is true, so the result stays, but one thing was not said."""
    c = replace(BASE, coverage="Fizik tedavi", procedure="Bel tedavisi, 10 seans", first_year=True, policy_start=date(2026, 8, 1), documents=())
    a = audit(c, CLEAN)
    assert a.stated["reason"] == "bekleme" and a.result == HOLDS
    assert a.unstated == ("belge",)
    assert audit(replace(c, documents=PLAN["Fizik tedavi"][4]), CLEAN).unstated == ()
    assert audit(BASE, CLEAN).unstated == ()
    without = [r for r in RULES if r.id != "KURAL-07"]          # no rule, no result
    assert audit(c, CLEAN, without).unstated == ()
