"""A fictional decision service that XAE-Frame checks from outside.

It is written separately on purpose and shares only the plan data with engine.py. If both
used the same functions, the same mistake would hide in both. Known faults can be switched on.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Any, Dict, FrozenSet

from src.claims.engine import EXCEPTIONS, INSTITUTIONS, PARENT, PLAN, Claim

FAULTS: Dict[str, str] = {
    "wrong_exception": "Two exceptions fit, the wrong one is applied",
    "network_date": "The date the institution joined the network is ignored",
    "product": "An agreement for one product is applied to the other",
    "parent_limit": "The parent coverage limit is overlooked",
    "added_rates": "Rates are added instead of applied one after the other",
    "cancelled_stays": "A cancelled provision still counts against the limit",
    "update_twice": "An update counts against the limit twice",
    "query_differs": "The query and the provision apply different exceptions",
    "wrong_reason": "The stated reason is a real rule, but it does not lead to the denial",
    "waiting_ignored": "The waiting period is not checked, the claim is approved",
    "exclusion_ignored": "A procedure that is not covered is approved",
    "duplicate_ignored": "An invoice that was already processed is approved again",
    "over_limit_denied": "A request above the remaining limit is denied, instead of paid up to the limit",
}
QUERY, PROVISION = "sorgu", "provizyon"


def run(c: Claim, faults: FrozenSet[str] = frozenset(), channel: str = PROVISION) -> Dict[str, Any]:
    limit, waiting, inside_rate, outside_rate, needed = PLAN[c.coverage]
    left = limit - c.used
    if "parent_limit" not in faults:
        left = min(left, PARENT[c.coverage][1] - c.parent_used)
    age = (c.service_date - c.policy_start).days
    denials = [code for code, hit in (
        ("police", age < 0 or age >= 365), ("genel_istisna", c.excluded and "exclusion_ignored" not in faults),
        ("kisisel_istisna", c.personal == "kapsam dışı"),
        ("bekleme", c.first_year and age < waiting and "waiting_ignored" not in faults),
        ("limit", left <= 0 or ("over_limit_denied" in faults and c.amount > left)),
        ("mukerrer", c.duplicate and "duplicate_ignored" not in faults),
        ("belge", bool(set(needed) - set(c.documents)))) if hit]
    if denials:
        reason = denials[0]
        if "wrong_reason" in faults:
            reason = next((r for r in ("genel_istisna", "bekleme", "limit") if r not in denials), reason)
        return {"blocked": True, "reason": reason, "payable": 0.0, "limit_drawn": 0.0}

    group, since = INSTITUTIONS.get(c.institution, ("", None))
    covered = c.in_network and (since is None or "network_date" in faults or since <= c.service_date)
    rate, used_rule = (inside_rate if covered else outside_rate), "plan"
    options = [e for e in EXCEPTIONS if covered and e.target and e.target in (c.institution, group)
               and (e.product in ("", c.product) or "product" in faults)
               and (not e.coverages or c.coverage in e.coverages)
               and e.start <= c.service_date < e.end + timedelta(days=1)]
    if options:
        options.sort(key=lambda e: e.priority + (0 if e.scope == "kurum" else 1000))
        wrong = "wrong_exception" in faults or ("query_differs" in faults and channel == QUERY)
        rate, used_rule = options[-1 if wrong else 0].rate, options[-1 if wrong else 0].id

    approved = min([c.amount, left] + ([c.personal_limit] if c.personal == "limitli" else []))
    extra = c.personal_rate if c.personal == "ek katılım" else 0.0
    company = approved * max(1 - rate - extra, 0) if "added_rates" in faults else approved * (1 - extra) * (1 - rate)
    drawn = approved
    if c.events[-1] == "iptal":
        company, drawn = 0.0, drawn if "cancelled_stays" in faults else 0.0
    if "güncelleme" in c.events and "update_twice" in faults:
        drawn *= 2
    return {"blocked": False, "reason": "", "exception": used_rule, "rate": rate, "approved": round(approved, 2),
            "payable": round(company, 2), "limit_drawn": round(drawn, 2)}
