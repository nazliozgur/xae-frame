"""Shared core: check a decision that another system made.

The core receives what the system stated and what the rules expect. It never changes
the other system and does not decide the case. Each check ends in one of three results.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from datetime import date
from numbers import Real
from typing import Any, Callable, Dict, Iterable, Mapping, Optional, Sequence, Tuple

HOLDS = "holds"
DOES_NOT_HOLD = "does_not_hold"
NOT_ENOUGH = "not_enough_evidence"

# Which way a decision went. Letting a case pass and blocking it are two different mistakes and are never added up.
RIGHT = "right_way"                 # says nothing about the amount or the reason, those can still be wrong
WRONGLY_PASSED = "wrongly_passed"   # it passed, the rules block it
WRONGLY_BLOCKED = "wrongly_blocked" # it was blocked, the rules let it pass


@dataclass(frozen=True)
class Basis:
    """What a result rests on: a rule of the institution, its version and the days it applies to."""
    id: str
    version: str
    valid_from: date
    valid_to: Optional[date] = None     # last day, None if it still applies
    name: str = ""

    def covers(self, day: date) -> bool:
        return self.valid_from <= day and (self.valid_to is None or day <= self.valid_to)


@dataclass(frozen=True)
class Check:
    name: str
    result: str
    evidence: Tuple[Tuple[str, Any, Any], ...] = ()   # (field, stated, expected), only where they differ or one is missing
    basis: Tuple[Basis, ...] = ()
    no_basis: Tuple[str, ...] = ()      # rules that were needed but not found for that day


CENT = 0.011        # amounts may differ by one cent, which is rounding
SAME = 1e-9         # any other number has to be equal; 0.1 + 0.2 and 0.3 count as equal


def _number(x: Any) -> bool:
    return isinstance(x, Real) and not isinstance(x, bool)      # Python counts True as 1


def readable(answer: Any, kinds: Mapping[str, type]) -> Tuple[Dict[str, Any], Tuple[str, ...]]:
    """Keep the fields that can be read and name the ones that cannot.

    Another system can send text or "not a number" where an amount belongs. Such a value is left out, so it counts as
    missing and proves nothing. Fields that are not in `kinds` are not read.
    """
    if not isinstance(answer, Mapping):
        return {}, ("answer",)
    given = {k: answer[k] for k in kinds if answer.get(k) is not None}
    good = {k: v for k, v in given.items()
            if (_number(v) and math.isfinite(v) if kinds[k] is float else isinstance(v, kinds[k]))}
    return good, tuple(k for k in given if k not in good)


def _same(a: Any, b: Any, tolerance: float) -> bool:
    if _number(a) and _number(b):
        return abs(a - b) <= tolerance
    return isinstance(a, bool) == isinstance(b, bool) and a == b    # no is not 0


def compare(name: str, stated: Mapping[str, Any], expected: Optional[Mapping[str, Any]], amounts: Iterable[str] = ()) -> Check:
    """Compare field by field. One real difference is enough to fail; a missing value alone proves nothing.

    `amounts` names the fields that are money. Only those may differ by one cent: for a rate, 0.01 is a whole point.
    """
    amounts = set(amounts)
    if not expected:
        return Check(name, NOT_ENOUGH)
    missing = tuple((k, stated.get(k), v) for k, v in expected.items() if stated.get(k) is None or v is None)
    differ = tuple((k, stated[k], v) for k, v in expected.items()
                   if stated.get(k) is not None and v is not None and not _same(stated[k], v, CENT if k in amounts else SAME))
    return Check(name, DOES_NOT_HOLD if differ else NOT_ENOUGH if missing else HOLDS, differ or missing)


def check_reason(name: str, blocked: Callable[[Any], Optional[bool]], only_reason: Any, no_reason: Any,
                 fixed: Any, fixed_expected: Optional[bool], given_by_rules: Optional[bool] = None) -> Check:
    """Run the system again: the stated reason alone must block the case, and removing it must clear the case.

    `fixed` is the original case without the stated reason. If the rules still block it and the system does not,
    the stated reason was true but another one was overlooked. `given_by_rules` tells whether the rules name that reason
    for this case: a system can act on a wrong reason every time, and running it again does not show that.
    """
    with_it, without_it = blocked(only_reason), blocked(no_reason)
    after = blocked(fixed)
    if with_it is None or without_it is None:
        return Check(name, NOT_ENOUGH)
    evidence = tuple(e for e in (("blocked_with_reason_only", with_it, True), ("blocked_without_reason", without_it, False),
                                 ("blocked_after_fix", after, fixed_expected),
                                 ("reason_given_by_rules", given_by_rules, True))
                     if None not in e and e[1] != e[2])
    unknown = after is None or fixed_expected is None
    return Check(name, DOES_NOT_HOLD if evidence else NOT_ENOUGH if unknown else HOLDS, evidence)


def in_force(rule_id: str, rules: Sequence[Basis], day: date) -> Optional[Basis]:
    """The version that applies on that day. None if there is no version, or more than one."""
    versions = [r for r in rules if r.id == rule_id and r.covers(day)]
    return versions[0] if len(versions) == 1 else None


def ground(check: Check, needs: Mapping[str, Iterable[str]], rules: Sequence[Basis], day: date) -> Check:
    """Attach the rules a check rests on. Without them the result becomes "not enough evidence".

    `needs` names the rules behind each compared field. A rule counts only if exactly one version covers the day.
    A difference is kept if its own rules are known, even when a rule behind another field is missing.
    """
    fields = [e[0] for e in check.evidence] or list(needs)
    found = {f: {i: in_force(i, rules, day) for i in needs.get(f, ())} or {f: None} for f in fields}
    known = [f for f in fields if all(found[f].values())]
    evidence = tuple(e for e in check.evidence if e[0] in known)
    basis = tuple(dict.fromkeys(b for f in known for b in found[f].values()))
    missing = tuple(dict.fromkeys(i for f in fields for i, b in found[f].items() if b is None))
    proven = bool(evidence) if check.result == DOES_NOT_HOLD else bool(basis) and not missing
    return replace(check, result=check.result if proven else NOT_ENOUGH, evidence=evidence, basis=basis, no_basis=missing)


def outcome(stated: Optional[bool], expected: Optional[bool], needs: Iterable[str], rules: Sequence[Basis], day: date) -> str:
    """Compare only whether the case was blocked, for blocked and for passed cases alike.

    `needs` names the rules that say whether the case is blocked. Without them, or without an answer, no side is taken.
    """
    check = ground(compare("outcome", {"blocked": stated}, {"blocked": expected}), {"blocked": needs}, rules, day)
    if check.result != DOES_NOT_HOLD:
        return RIGHT if check.result == HOLDS else NOT_ENOUGH
    return WRONGLY_BLOCKED if stated else WRONGLY_PASSED


def overall(checks: Iterable[Check]) -> str:
    results = {c.result for c in checks}
    return DOES_NOT_HOLD if DOES_NOT_HOLD in results else NOT_ENOUGH if NOT_ENOUGH in results or not results else HOLDS
