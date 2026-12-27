"""The checks on another system's decision, with a toy case that has nothing to do with a sector."""
from datetime import date

from src.core.audit import DOES_NOT_HOLD, HOLDS, NOT_ENOUGH, Basis, Check, check_reason, compare, ground, overall


def test_compare_shows_only_the_fields_that_differ():
    c = compare("rules", {"a": 1.0, "b": "x"}, {"a": 1.005, "b": "y"})
    assert (c.result, c.evidence) == (DOES_NOT_HOLD, (("b", "x", "y"),))


def test_one_cent_is_rounding_and_two_cents_are_a_difference():
    assert compare("rules", {"a": 100.01}, {"a": 100.0}).result == HOLDS
    assert compare("rules", {"a": 100.02}, {"a": 100.0}).result == DOES_NOT_HOLD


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
