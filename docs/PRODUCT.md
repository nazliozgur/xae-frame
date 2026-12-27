# Product principles

Read this before adding, changing or removing a feature. The current state is in the [README](../README.md); the reasons behind the structure are in [`docs/architecture`](architecture).

## What XAE-Frame does

Another system makes a decision and gives a reason. XAE-Frame works the case out again from the institution's own rules, tests the reason, and shows an expert what it found.

It is for institutions whose systems decide automatically and who need to know when one of those decisions is wrong. Health insurance is the first example. The product is not an insurance product.

## Principles

1. **The other system decides, XAE-Frame checks, an expert has the final say.** XAE-Frame never approves, denies or stops a case, and never writes to the system it checks.
2. **No rule, no result.** Every result names the rule, its version and its dates. If the rule is missing, two versions overlap or a value is absent, the result is "not enough evidence".
3. **Three results only:** holds, does not hold, not enough evidence. The third one is never hidden, in a screen or in a report.
4. **A finding and a warning are different things.** A finding shows a broken rule. A warning says a case is unusual. A warning never changes a result or a total.
5. **An advised fix is tested first.** The decision is run again before a way out is shown.
6. **The core knows no sector.** Sector words, rules and screens belong to a module. A test checks this.
7. **Findings point to a rule and an institution, not to a person or a team.** The purpose is to repair the calculation.
8. **A difference is not a saving.** An amount counts as money gained or lost only after an expert confirms it.

## Who uses it

| View | Question it answers | Sees names of insured people |
|---|---|---|
| Expert | Is this decision right, and what do I do with it? | Yes |
| Manager | What went wrong, how much, where, and what should be checked next? | No |
| Administrator | Which rules are in use, and who changed what? | No |

A new screen belongs to one of these views. Say which one before building it.

## Is a feature worth building?

It needs an answer to all four:

1. Which concrete problem does it solve?
2. How is the result measured?
3. Can it be explained in two minutes?
4. Who would pay for it, and why?

## Scope of the first release (31 January 2027)

**In:** one module (health insurance provisions and claims), synthetic data, a demo that opens from a link and can be shown in five minutes.

**Later:** a second sector, machine learning models and AI agents as the system being checked, reading rules out of documents, login and access control on a server, a language model of any kind.

The order of the roadmap changes only with the owner's approval.

## Words we use

- Do not write "first", "only", "compliant" or "production-ready". Similar products exist, and nothing here has been assessed against a standard.
- What does not run yet is called a target.
- Numbers come from a run of the code. Results on synthetic data are called that, and never presented as an effect in real life.
- Terms on the screen come from public policy documents and regulations.
- GitHub is in English. The demo is in Turkish.
