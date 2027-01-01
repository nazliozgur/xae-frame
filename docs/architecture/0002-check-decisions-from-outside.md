# ADR 2: Check decisions made by another system

**Status:** Accepted. The three checks run on a fictional service inside this repository (26 December 2026). A system outside it has not been tried.
**Date:** 25 December 2026

## Context

When this was written, each module in this repository made the decision and explained it. Institutions already have systems that decide. A tool that can only explain its own decisions is of little use to them.

## Decision

XAE-Frame does not make the decision. It receives a decision and its reason from another system and checks them:

| Check | Question | Today |
|---|---|---|
| 1. Rules | Does the decision follow the institution's rules? | Built for health insurance (`src/core/audit.py`, `src/claims/audit.py`) |
| 2. Reason | If the condition named in the reason changes, does the decision change? | Built. The rules must give the same reason, the stated reason alone must block the case, removing it must clear it, and no other reason may be overlooked |
| 3. Consistency | Do similar cases, and different versions of the rules, get consistent decisions? | Built only for the query and the provision of the same case |

Each check ends in one of three results: **holds**, **does not hold**, **not enough evidence**. The result is stored with its evidence and goes to an expert, who decides.

## Why "not enough evidence" is a result

If a value is missing, or the other system cannot be run again, neither "holds" nor "does not hold" would be true. The threshold checks in `src/compliance/governance.py` already work this way: a missing value used to be reported as a failed check and is now reported as not enough evidence.

An answer of the other system is read before it is compared. A missing field, text where an amount belongs, a reason that is not in the list, or no answer at all proves nothing, so the result is "not enough evidence" and the field or the error is named. A difference that is already certain is kept (1 January 2027).

## Consequences

- The service that is checked shares only its plan data with the rules that check it. If both used the same functions, the same mistake would hide in both.
- The core needs a way to call a decision system it does not own. The current `Module` record takes Python functions, so a separate service can sit behind `decide`, but this has not been tried.
- Evidence has to include what was changed, both decisions, and the version of the rules. The rule versions were added on 27 December 2026, see [ADR 3](0003-what-a-result-rests-on.md).
- Check 2 needs a system that can be run again without side effects.
- Rule engines and decision services come first. Machine learning models and AI agents come after the first release.
- The core stays free of sector terms. A test checks this.
