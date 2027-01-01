"""Checks the fictional decision service with the shared core. Run as a module to print the measurement."""
from __future__ import annotations

import json
from dataclasses import dataclass, replace
from datetime import timedelta
from typing import Any, Callable, Dict, FrozenSet, List, Optional, Sequence, Tuple

from src.claims.decision_service import FAULTS, PROVISION, QUERY, run
from src.claims.engine import PLAN, Claim, decide, find_reasons
from src.claims.rules import DENIAL, RULES
from src.claims.synthetic import add_provision_fields, make_claims
from src.core import audit as core

Service = Callable[[Claim, str], Dict[str, Any]]
AMOUNTS = ("approved", "payable", "limit_drawn")
KINDS = {"blocked": bool, "reason": str, "exception": str, "rate": float, **dict.fromkeys(AMOUNTS, float)}


@dataclass(frozen=True)
class Audit:
    result: str
    checks: Tuple[core.Check, ...]
    stated: Dict[str, Any]
    expected: Optional[Dict[str, Any]]
    amount_known: bool                  # every rule behind the expected amount was in force
    outcome: str                        # right way, wrongly passed, wrongly blocked, or not enough evidence
    unstated: Tuple[str, ...] = ()      # reasons the rules give for this denial and the system did not write, a warning only
    problems: Tuple[str, ...] = ()      # fields of the answer that could not be read, or the error if there was no answer

    @property
    def difference(self) -> float:
        """Paid by the system minus expected by the rules. Zero if the amount could not be checked.

        One cent is treated as rounding, like in core.compare."""
        found = {field: (stated, want) for field, stated, want in self.checks[0].evidence}
        stated, want = found.get("payable", (0.0, 0.0))
        return 0.0 if stated is None or want is None else round(stated - want, 2)


def expected(c: Claim) -> Optional[Dict[str, Any]]:
    d = decide(c)
    if d.denied:
        return {"blocked": True, "payable": 0.0, "limit_drawn": 0.0}
    if d.undecided:
        return None
    cancelled = c.events[-1] == "iptal"
    return {"blocked": False, "exception": d.exception or "plan", "rate": d.copay_rate, "approved": d.eligible,
            "payable": 0.0 if cancelled else d.payable, "limit_drawn": 0.0 if cancelled else d.eligible}


def clear(c: Claim, code: str) -> Claim:
    """Switch one denial condition off. This is only for testing a reason, it is not advice to anyone."""
    if code == "police":
        waiting = any(r.code == "bekleme" for r in find_reasons(c))
        return replace(c, policy_start=c.service_date - timedelta(days=0 if waiting else 364), first_year=waiting)
    return replace(c, **{
        "genel_istisna": {"excluded": False}, "kisisel_istisna": {"personal": "yok"}, "bekleme": {"first_year": False},
        "limit": {"used": 0.0, "parent_used": 0.0}, "mukerrer": {"duplicate": False},
        "belge": {"documents": PLAN[c.coverage][4]}}[code])


def rules_behind(c: Claim, rules: Sequence[core.Basis]) -> Dict[str, List[str]]:
    """The rules behind each field of the expected decision."""
    d = decide(c)
    if d.denied:
        hits = [DENIAL[r.code] for r in d.reasons]
        # One known reason is enough to deny, so an unknown second one does not weaken the result.
        known = [h for h in hits if core.in_force(h, rules, c.service_date)] or hits
        return {"blocked": known, "payable": known, "limit_drawn": known}
    if d.undecided:
        return {"exception": ["KURAL-09"]}
    rate = ["KURAL-08", "KURAL-09"]
    approved = ["KURAL-05"] + ["KURAL-03"] * (c.personal == "limitli")
    amount = approved + rate + ["KURAL-10"] + ["KURAL-03"] * (c.personal == "ek katılım")
    return {"blocked": list(DENIAL.values()), "exception": rate, "rate": rate, "approved": approved,
            "payable": amount, "limit_drawn": approved + ["KURAL-11"]}


def ask(service: Service, c: Claim, channel: str) -> Tuple[Dict[str, Any], Tuple[str, ...]]:
    """The answer of the decision system and what is wrong with it. An outage is not a finding about the decision."""
    try:
        answer = service(c, channel)
    except OSError as error:            # no connection, no access, no answer in time
        return {}, (type(error).__name__,)
    stated, problems = core.readable(answer, KINDS)
    if "blocked" not in stated and not {"answer", "blocked"} & set(problems):
        problems += ("blocked",)
    if stated.get("blocked") and stated.get("reason") not in DENIAL and "reason" not in problems:
        problems += ("reason",)
    return stated, problems


def audit(c: Claim, service: Service, rules: Sequence[core.Basis] = RULES) -> Audit:
    (stated, problems), want = ask(service, c, PROVISION), expected(c)
    needs, denied = rules_behind(c, rules), bool(find_reasons(c))
    denial_rules = needs.get("blocked", list(DENIAL.values()))
    blocked, reason = stated.get("blocked"), stated.get("reason")
    if blocked and not denied:
        # The amount of a wrong denial is only known if it is known that nothing denies the claim.
        # If two exceptions tie, the amount stays unknown, but the denial is still wrong.
        want = want or {"blocked": False}
        needs = {**{k: needs.get(k, []) + denial_rules for k in want}, "blocked": denial_rules}
    checks = [core.ground(core.compare("rules", stated, want, AMOUNTS), needs, rules, c.service_date)]
    amount_known = "payable" in (want or ()) and "payable" in stated and all(core.in_force(i, rules, c.service_date) for i in needs["payable"])
    if blocked and "reason" in problems:
        checks.append(core.Check("reason", core.NOT_ENOUGH))    # a reason that is not in the list cannot be tested
    elif blocked:
        only = c
        for r in find_reasons(c):
            if r.code != reason:
                only = clear(only, r.code)
        fixed = clear(c, reason)
        left = [DENIAL[r.code] for r in find_reasons(fixed)]
        check = core.check_reason("reason", lambda x: ask(service, x, PROVISION)[0].get("blocked"), only,
                                  clear(only, reason), fixed, bool(left),
                                  reason in [r.code for r in find_reasons(c)])
        own = ["KURAL-12", DENIAL[reason]]
        checks.append(core.ground(check, {"blocked_with_reason_only": own, "blocked_without_reason": own, "reason_given_by_rules": own,
                                          "blocked_after_fix": own + left}, rules, c.service_date))
    answer, more = ask(service, c, QUERY)
    query = {k: answer.get(k) for k in ("blocked", "exception", "payable") if k in answer or k in stated}
    checks.append(core.ground(core.compare("consistency", stated, query, AMOUNTS), {k: ["KURAL-13"] for k in query}, rules, c.service_date))
    return Audit(core.overall(checks), tuple(checks), stated, want, amount_known,
                 core.outcome(blocked, denied, denial_rules, rules, c.service_date),
                 tuple(r.code for r in find_reasons(c) if blocked and r.code != reason and core.in_force(DENIAL[r.code], rules, c.service_date)),
                 tuple(dict.fromkeys(problems + more)))


def service_with(faults: FrozenSet[str]) -> Service:
    return lambda c, channel: run(c, faults, channel)


WAYS = (core.WRONGLY_PASSED, core.WRONGLY_BLOCKED)


def measure_faults(claims: List[Claim]) -> Dict[str, Dict[str, Any]]:
    """Switch the faults on one at a time and count what the checks find.

    affected: the stated decision differs from the one without the fault.
    hidden: the stated decision is the same, but the fault shows once the stated reason is fixed.
    In the row "none" every finding would be a false alarm.
    wrongly_passed, wrongly_blocked: the same count for each way to be wrong. "real" compares the service with and
    without the fault and does not use the checks. "false_alarm" is a finding for a decision that went the right way.
    """
    good, out = service_with(frozenset()), {}
    for name in ("none", *FAULTS):
        bad = service_with(frozenset() if name == "none" else frozenset({name}))
        row = {"affected": 0, "found": 0, "missed": 0, "not_enough_evidence": 0, "hidden": 0,
               **{w: {"real": 0, "found": 0, "missed": 0, "not_enough_evidence": 0, "false_alarm": 0} for w in WAYS}}
        for c in claims:
            affected = any(bad(c, ch) != good(c, ch) for ch in (PROVISION, QUERY))
            a = audit(c, bad)
            result = a.result
            now, before = bad(c, PROVISION)["blocked"], good(c, PROVISION)["blocked"]
            real = None if now == before else core.WRONGLY_BLOCKED if now else core.WRONGLY_PASSED
            for w in WAYS:
                row[w]["real"] += w == real
                row[w]["found"] += w == real == a.outcome
                row[w]["not_enough_evidence"] += w == real and a.outcome == core.NOT_ENOUGH
                row[w]["missed"] += w == real and a.outcome not in (w, core.NOT_ENOUGH)
                row[w]["false_alarm"] += w == a.outcome != real
            row["affected"] += affected
            row["found"] += affected and result == core.DOES_NOT_HOLD
            row["missed"] += affected and result == core.HOLDS
            row["not_enough_evidence"] += result == core.NOT_ENOUGH
            row["hidden"] += not affected and result == core.DOES_NOT_HOLD
        out[name] = row
    return out


if __name__ == "__main__":
    print(json.dumps(measure_faults(add_provision_fields(make_claims())), indent=1))
