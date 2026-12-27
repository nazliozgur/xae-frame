# ADR 3: Every result names what it rests on

**Status:** Accepted. The first part runs in the health insurance example. The setup steps below are a target.
**Date:** 27 December 2026

## The question

If an institution buys XAE-Frame, how does the product know that an amount is wrong?

It does not know by itself. It works the case out from the institution's own rules and compares. So a result is only as good as the rule behind it, and the reader has to see which rule that was.

## Decision

Each check carries the rules it used: number, version, first day and last day (`Basis` in `src/core/audit.py`). `ground()` applies three rules:

1. A rule counts only if exactly one version of it covers the day of the case. No version, or two at once, means there is no basis.
2. Without a basis, neither "holds" nor "does not hold" can be said. The result becomes "not enough evidence" and the missing rule is named.
3. A difference is kept if its own rules are known, even when a rule behind another field is missing.

The health insurance example has 13 fictional rules, all in version 1.0 from 1 January 2026 (`src/claims/rules.py`).

A finding and a warning are kept apart. A finding shows that a rule was broken. A warning says that something is unusual, for example an amount far above similar cases. It rests on a statistical expectation, breaks no rule and never changes a result.

## Setting it up at an institution (target, none of this is built)

1. **Connect.** Read-only access to the decisions and to a test copy of the decision system. The software runs on the institution's own servers or in its own cloud, so the cases stay there.
2. **Define the rules.** The institution supplies its rules with number, version and dates. An analyst approves each one before it is used.
3. **Match the fields.** The institution's field names are matched to the ones the checks use. An unclear match is a question for a person.
4. **Try it on past cases.** Cases whose correct result has already been confirmed show whether the rules were entered correctly. A difference here may be a mistake in our rules and not in the system.
5. **Keep checking.** First every night, on all new decisions. Then on old cases before a new version of the service goes live. A warning at the moment of the decision comes last. The product only reads; it does not stop a decision.

## What this does not solve

- If the institution gives a wrong rule, the check confirms the wrong result. Step 4 is there to catch some of these.
- Only the rule list has versions. The calculation behind it exists once, so two versions of a limit cannot yet be compared.
- The version is chosen by the date of the case. In insurance some terms may follow the start of the policy. This needs an answer from a claims expert.
- Checks 1 and 2 need the decision system to be run again without drawing from the real limit. That requires a test copy.

## Why not something else

| Option | Why not |
|---|---|
| Show the rule number only in the text | Nothing would stop a result that has no rule behind it |
| Ask a language model whether the decision is right | The answer would have no rule, version or date to check |
| Learn the rules from past decisions | Past decisions contain the mistakes we are looking for. A pattern can be a candidate for a rule, and a person has to approve it |

An earlier source for the idea: a [proposal for computable payer-provider contracts](https://hmpi.org/wp-content/uploads/2026/02/Appendix-Technical-Requirements-for-a-Computable-PayerProvider-Contract-Digital-Adjudication-Platform-01292026-002.pdf) (2026) asks for a log that names the rule layer used in every decision.
