# ADR 4: Approvals are checked like denials, and the two mistakes are counted apart

**Status:** Accepted. Runs in the health insurance example and in the shared tests for every module.
**Date:** 29 December 2026

## The question

A wrong denial has someone who may object. A wrong approval has nobody: the person is paid and the system reports no problem. A tool that starts from complaints never sees it. The core already compared approvals with the rules, but a report could not say how many were wrong, because every finding had the same name.

## Decision

`outcome()` in `src/core/audit.py` compares one thing only: did the case pass, or was it blocked? It uses no sector terms.

| Result | Meaning |
|---|---|
| `wrongly_passed` | It passed, the rules block it |
| `wrongly_blocked` | It was blocked, the rules let it pass |
| `right_way` | The system and the rules agree. The amount or the reason can still be wrong |
| `not_enough_evidence` | A rule or an answer is missing, so no side is taken |

1. The two mistakes are never added up into one rate. They cost different things and are repaired in different places.
2. A right decision with a wrong amount is a third thing and stays out of both numbers.
3. To call a denial wrong, every denial rule has to be known. The missing one might be the rule that denies the case. To call an approval wrong, one known rule that denies the case is enough.
4. Every module goes through the same test in `tests/core/test_module_contract.py`: a system that lets everything pass, a system that blocks everything and one that is right.

## What came up while building it

- The one-cent tolerance for amounts was also used for rates. 20% and 21% counted as equal. Tolerance now applies only to the fields that a module names as amounts.
- A system can believe its own wrong reason. It then blocks the case with that reason and clears it without, so running it again finds nothing. The check now also asks whether the rules give that reason for the case. On the synthetic data this closed 154 misses.

## What this does not solve

- It finds what the rules can see. A treatment that breaks no rule but was not needed stays an approval.
- The measurement uses faults and rules from the same project. It is not a detection rate for a real system.
- A case with three or more reasons can hide one that was overlooked, see the limits in the [README](../../README.md#limits).
