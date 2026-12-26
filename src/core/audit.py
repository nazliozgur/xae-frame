"""Shared core: check a decision that another system made.

The core receives what the system stated and what the rules expect. It never changes
the other system and does not decide the case. Each check ends in one of three results.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable, Mapping, Optional, Tuple

HOLDS = "holds"
DOES_NOT_HOLD = "does_not_hold"
NOT_ENOUGH = "not_enough_evidence"


@dataclass(frozen=True)
class Check:
    name: str
    result: str
    evidence: Tuple[Tuple[str, Any, Any], ...] = ()   # (field, stated, expected), only where they differ or one is missing


def _same(a: Any, b: Any, tolerance: float) -> bool:
    numbers = all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (a, b))
    return abs(a - b) <= tolerance if numbers else a == b


def compare(name: str, stated: Mapping[str, Any], expected: Optional[Mapping[str, Any]], tolerance: float = 0.011) -> Check:
    """Compare field by field. One real difference is enough to fail; a missing value alone proves nothing."""
    if not expected:
        return Check(name, NOT_ENOUGH)
    missing = tuple((k, stated.get(k), v) for k, v in expected.items() if stated.get(k) is None or v is None)
    differ = tuple((k, stated[k], v) for k, v in expected.items()
                   if stated.get(k) is not None and v is not None and not _same(stated[k], v, tolerance))
    return Check(name, DOES_NOT_HOLD if differ else NOT_ENOUGH if missing else HOLDS, differ or missing)


def check_reason(name: str, blocked: Callable[[Any], Optional[bool]], only_reason: Any, no_reason: Any,
                 fixed: Any, fixed_expected: Optional[bool]) -> Check:
    """Run the system again: the stated reason alone must block the case, and removing it must clear the case.

    `fixed` is the original case without the stated reason. If the rules still block it and the system does not,
    the stated reason was true but another one was overlooked.
    """
    with_it, without_it = blocked(only_reason), blocked(no_reason)
    after = blocked(fixed)
    if with_it is None or without_it is None:
        return Check(name, NOT_ENOUGH)
    evidence = tuple(e for e in (("blocked_with_reason_only", with_it, True), ("blocked_without_reason", without_it, False),
                                 ("blocked_after_fix", after, fixed_expected))
                     if None not in e and e[1] != e[2])
    unknown = after is None or fixed_expected is None
    return Check(name, DOES_NOT_HOLD if evidence else NOT_ENOUGH if unknown else HOLDS, evidence)


def overall(checks: Iterable[Check]) -> str:
    results = {c.result for c in checks}
    return DOES_NOT_HOLD if DOES_NOT_HOLD in results else NOT_ENOUGH if NOT_ENOUGH in results or not results else HOLDS
