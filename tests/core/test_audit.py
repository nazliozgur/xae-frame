"""The checks on another system's decision, with a toy case that has nothing to do with a sector."""
from src.core.audit import DOES_NOT_HOLD, HOLDS, NOT_ENOUGH, Check, check_reason, compare, overall


def test_compare_shows_only_the_fields_that_differ():
    c = compare("rules", {"a": 1.0, "b": "x"}, {"a": 1.005, "b": "y"})
    assert (c.result, c.evidence) == (DOES_NOT_HOLD, (("b", "x", "y"),))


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
