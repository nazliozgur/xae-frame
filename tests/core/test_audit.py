"""The checks on another system's decision, with a toy case that has nothing to do with a sector."""
from datetime import date

import pytest

from src.core.audit import (DOES_NOT_HOLD, HOLDS, NOT_ENOUGH, RIGHT, WRONGLY_BLOCKED, WRONGLY_PASSED, Basis, Check,
                            check_reason, compare, ground, outcome, overall, readable)


def test_compare_shows_only_the_fields_that_differ():
    c = compare("rules", {"a": 1.0, "b": "x"}, {"a": 1.005, "b": "y"}, amounts=["a"])
    assert (c.result, c.evidence) == (DOES_NOT_HOLD, (("b", "x", "y"),))


def test_one_cent_is_rounding_and_two_cents_are_a_difference():
    assert compare("rules", {"a": 100.01}, {"a": 100.0}, amounts=["a"]).result == HOLDS
    assert compare("rules", {"a": 100.02}, {"a": 100.0}, amounts=["a"]).result == DOES_NOT_HOLD


def test_one_cent_of_tolerance_is_only_for_amounts():
    """A rate of 21% instead of 20% is a difference of 0.01, less than the cent allowed for an amount."""
    c = compare("rules", {"rate": 0.21, "amount": 80.0}, {"rate": 0.20, "amount": 80.0}, amounts=["amount"])
    assert (c.result, c.evidence) == (DOES_NOT_HOLD, (("rate", 0.21, 0.20),))
    assert compare("rules", {"rate": 0.1 + 0.2}, {"rate": 0.3}).result == HOLDS   # the same number for a person


def test_a_missing_value_is_not_a_failure():
    assert compare("rules", {"a": None}, {"a": 1}).result == NOT_ENOUGH
    assert compare("rules", {}, None).result == NOT_ENOUGH


def test_a_real_difference_counts_even_if_another_value_is_missing():
    assert compare("rules", {"a": None, "b": 2}, {"a": 1, "b": 1}).result == DOES_NOT_HOLD


def door(case):
    """A door is blocked while any lock is closed."""
    return bool(case)


def test_reason_holds_only_if_it_blocks_alone_and_nothing_else_is_overlooked():
    assert check_reason("reason", door, {"a"}, set(), {"b"}, True).result == HOLDS
    assert check_reason("reason", door, set(), set(), {"a"}, True).result == DOES_NOT_HOLD   # stated reason blocks nothing
    assert check_reason("reason", door, {"a"}, {"b"}, {"b"}, True).result == DOES_NOT_HOLD   # still blocked without it
    assert check_reason("reason", door, {"a"}, set(), set(), True).result == DOES_NOT_HOLD   # the rules see a second reason


def test_a_reason_the_rules_do_not_give_does_not_hold():
    """The system is sure of its reason and acts on it every time. The rules do not know that reason for this case."""
    run = (door, {"a"}, set(), {"b"}, True)
    assert check_reason("reason", *run, given_by_rules=True).result == HOLDS
    c = check_reason("reason", *run, given_by_rules=False)
    assert (c.result, c.evidence) == (DOES_NOT_HOLD, (("reason_given_by_rules", False, True),))


def test_a_system_that_cannot_be_run_again_gives_no_evidence():
    assert check_reason("reason", lambda case: None, 1, 2, 3, True).result == NOT_ENOUGH


def test_overall_result():
    ok, bad, none = Check("x", HOLDS), Check("x", DOES_NOT_HOLD), Check("x", NOT_ENOUGH)
    assert [overall(x) for x in ([ok, ok], [ok, none], [none, bad], [])] == [HOLDS, NOT_ENOUGH, DOES_NOT_HOLD, NOT_ENOUGH]


def test_no_answer_after_the_fix_is_not_reported_as_holding():
    """The system answers for the first two runs but not for the case without the stated reason."""
    answers = {"only": True, "none": False, "fixed": None}
    assert check_reason("reason", answers.get, "only", "none", "fixed", True).result == NOT_ENOUGH
    answers["only"] = False
    assert check_reason("reason", answers.get, "only", "none", "fixed", True).result == DOES_NOT_HOLD


# What a result rests on
DAY = date(2026, 5, 1)
R1, R2 = Basis("R-1", "1.0", date(2026, 1, 1)), Basis("R-2", "1.0", date(2026, 1, 1))


def test_a_result_names_the_rules_it_rests_on():
    c = ground(compare("rules", {"a": 1, "b": 1}, {"a": 1, "b": 1}), {"a": ["R-1"], "b": ["R-1", "R-2"]}, [R1, R2], DAY)
    assert (c.result, c.basis, c.no_basis) == (HOLDS, (R1, R2), ())


def test_a_result_without_its_rule_is_not_enough_evidence():
    for stated in (1, 2):   # it does not matter whether the check itself held or failed
        c = ground(compare("rules", {"a": stated}, {"a": 1}), {"a": ["R-1"]}, [], DAY)
        assert (c.result, c.evidence, c.no_basis) == (NOT_ENOUGH, (), ("R-1",))


def test_a_difference_with_a_known_rule_still_counts_when_another_rule_is_missing():
    c = ground(compare("rules", {"a": 2, "b": 2}, {"a": 1, "b": 1}), {"a": ["R-1"], "b": ["R-2"]}, [R1], DAY)
    assert (c.result, c.evidence, c.basis, c.no_basis) == (DOES_NOT_HOLD, (("a", 2, 1),), (R1,), ("R-2",))


def test_the_version_in_force_on_the_day_is_used():
    old, new = Basis("R-1", "1.0", date(2025, 1, 1), date(2025, 12, 31)), Basis("R-1", "2.0", date(2026, 1, 1))
    held = compare("rules", {"a": 1}, {"a": 1})
    assert ground(held, {"a": ["R-1"]}, [old, new], date(2025, 12, 31)).basis == (old,)
    assert ground(held, {"a": ["R-1"]}, [old, new], date(2026, 1, 1)).basis == (new,)
    assert ground(held, {"a": ["R-1"]}, [old, new], date(2024, 12, 31)).result == NOT_ENOUGH


def test_two_versions_for_the_same_day_are_not_a_basis():
    twice = [R1, Basis("R-1", "1.1", date(2026, 3, 1))]
    assert ground(compare("rules", {"a": 1}, {"a": 1}), {"a": ["R-1"]}, twice, DAY).result == NOT_ENOUGH


def test_a_field_nobody_gave_a_rule_for_has_no_basis():
    c = ground(compare("rules", {"a": 2}, {"a": 1}), {}, [R1], DAY)
    assert (c.result, c.no_basis) == (NOT_ENOUGH, ("a",))


# Which way a decision went wrong
@pytest.mark.parametrize("stated, expected, result", [
    (False, True, WRONGLY_PASSED), (True, False, WRONGLY_BLOCKED), (True, True, RIGHT), (False, False, RIGHT)])
def test_the_two_ways_to_be_wrong_have_their_own_names(stated, expected, result):
    assert outcome(stated, expected, ["R-1"], [R1], DAY) == result


def test_the_way_a_decision_went_wrong_is_not_stated_without_a_rule_or_an_answer():
    assert outcome(False, True, ["R-2"], [R1], DAY) == NOT_ENOUGH
    assert outcome(False, True, [], [R1], DAY) == NOT_ENOUGH
    assert outcome(None, True, ["R-1"], [R1], DAY) == NOT_ENOUGH
    assert outcome(True, None, ["R-1"], [R1], DAY) == NOT_ENOUGH


# Answers that cannot be read
def test_yes_is_not_one_and_no_is_not_zero():
    for a, b in ((0, False), (1, True), (False, 0.0)):
        assert compare("rules", {"a": a}, {"a": b}).result == DOES_NOT_HOLD


def test_only_values_of_the_right_kind_are_read():
    kinds = {"blocked": bool, "amount": float, "reason": str}
    assert readable({"blocked": True, "amount": 5, "reason": "a", "other": 1}, kinds) == ({"blocked": True, "amount": 5, "reason": "a"}, ())
    for bad in ({"blocked": 0}, {"amount": "5"}, {"amount": True}, {"amount": float("nan")}, {"amount": float("inf")}, {"reason": 3}):
        assert readable(bad, kinds) == ({}, tuple(bad))
    assert readable(None, kinds) == readable("text", kinds) == ({}, ("answer",))
