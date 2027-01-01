# XAE-Frame

**Checks decisions made by another system: does the decision follow the rules, does its reason hold, is it consistent?**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)

When a system makes a decision, it usually shows a result and a reason. XAE-Frame takes both, works the case out again from the rules, removes the stated reason to see whether the decision changes, and reports what it found. It never changes the other system. An expert has the final say.

The core is separate from the subject it works on. A module supplies the rules, the reasons and the possible fixes. Health insurance is the first example, not the product.

XAE-Frame started as a graduation project for the M.Sc. in Management Information Systems at Istanbul University. The first chapter studied personalization on Amazon reviews. The second moved to decisions that affect a person, where a wrong or incomplete explanation costs time and money.

> **Status: working prototype.** This is not production software, and it has not been assessed against any standard or regulation. The Amazon reviews are public data. Everything else (cases, rules, prices, people) is fictional.

## What works today and what is the target

In the target design another system makes the decision: a rule engine or a decision service. Today that system is a fictional service in this repository, written separately from the rules that check it.

```mermaid
flowchart LR
    A[Decision system] -->|decision and reason| B[XAE-Frame core]
    B --> C[1. Does it follow the rules?]
    B --> D[2. Does the reason hold?]
    B --> E[3. Is it consistent?]
    C --> F[Result with evidence]
    D --> F
    E --> F
    F --> G[Expert decides]
```

| Part | Today | Target |
|---|---|---|
| Where the decision comes from | A fictional service in this repository | A separate system |
| 1. Does the decision follow the institution's rules? | Works for health insurance: approval or denial, exception, rate, amounts, limit | More rules, other sectors |
| Which way is it wrong? | A case that should have been blocked but passed, and a case that was blocked but should have passed, are counted apart. Both modules and a toy example pass the same test | The same for every new module |
| 2. Does the reason hold? | Works for health insurance: the rules give the same reason, and the system is run again with and without it | The same check on a separate system |
| 3. Is the decision consistent? | Compares the query and the provision for the same case | Also compares similar cases and rule versions |
| Result | Holds, does not hold, or not enough evidence | The same |
| If the system gives a broken answer or none | The result is "not enough evidence" and names the field or the error. Tested with simulated answers and errors | The same on a separate system, with waiting times measured |
| What a result rests on | The number, version and start date of each rule. If a rule is missing, there is no result | Also confirmed sample cases and legislation, each approved by a person |
| Evidence | Shown on the screen, lost when the page is closed | Stored with the result |
| Final decision | The expert, in the demo | The expert |

Machine learning models and AI agents as decision systems come after the first release. The design is described in [`docs/architecture/0002-check-decisions-from-outside.md`](docs/architecture/0002-check-decisions-from-outside.md).

## First example: health insurance provisions and claims

A "provizyon" is the approval a hospital asks for before the insurer pays. The system behind it picks the agreement that applies to the hospital (an "istisna", an exception to the plan), takes the copay, checks the limits and draws the amount from them. A small change in that service can break the calculation without anyone noticing.

XAE-Frame works out the same case separately and compares the two results. If two exceptions fit one case:

1. Those that do not fit the date, the institution, the product or the coverage are dropped.
2. The narrower scope wins: an exception for one hospital comes before one for its group.
3. If the scope is the same, the smaller priority number wins.
4. If they are still equal, the result is "not enough evidence" and an expert chooses. The engine does not guess.

This order is invented for the demo. In real use the institution supplies its own order.

Every result names the rules behind it, with their version and the date they came into force. If a rule was not in force on the day of the treatment, or two versions overlap, the result is "not enough evidence". [`docs/architecture/0003-what-a-result-rests-on.md`](docs/architecture/0003-what-a-result-rests-on.md) explains this and describes how the product could be set up at an institution.

Approvals are checked like denials. A person whose claim is denied by mistake can object. A claim that is approved by mistake brings no objection, so it stays unseen unless someone looks for it. [`docs/architecture/0004-approvals-and-denials.md`](docs/architecture/0004-approvals-and-denials.md) describes this.

For denied claims it also reports every blocking reason, not only the first, and runs the decision again before it shows a way out.

### Try the demo

No installation is needed. Download the repository and open `demo/index.html` in a browser. The interface is in Turkish and uses terms found in public health insurance policy documents.

![Work list with the result of each check](docs/figures/demo/claims_demo.png)

![Case page with the three checks and their evidence](docs/figures/demo/case_page.png)

The demo has three views. There is no login; the switch at the top shows how the work would be divided.

| View | For | Shows |
|---|---|---|
| Uzman | The claims expert | Cases with names, the checks, the decision, the letter |
| Yönetici | The manager | Five kinds of problem counted apart, from wrong approvals to wrong reasons, the decisions with a wrong amount, what failed, how much, in which institution, what to check next. No names, no decision buttons |
| Teknik | The administrator | Rules with their versions, conflicts between them, alert threshold, test results, audit log, access table. No cases |

![Report for the manager](docs/figures/demo/report.png)

- **Work list:** 21 sample cases with the system's decision, the result of the check, the finding and the difference in the amount. Previous and next stay inside the filtered list.
- **Difference chart:** one box for each decision with a wrong amount, labelled with the case, the finding and the amount. The area of a box is the size of the difference. Decisions without a difference are one line of numbers, and every decision is in the table under the chart.
- **Coverage of the report:** how many cases could be checked and how many amounts could be worked out. An amount that is not known stays empty in the copied table and is not written as zero.
- **Decision graph:** from the case data through the rules and the fields of the decision to the three checks, the result and the expert. The lines are the rules each field rests on in the audit. If something is wrong, the way to the wrong field is lit. Any box can be chosen to see what it rests on and what it reaches.
- **Case page:** the finding as the title, both amounts side by side, the three checks with their evidence and the rules they rest on, the exceptions that were used and dropped, ten policy and document checks, and a draft letter.
- **If the reason for denial is removed:** the result of fixing one reason, and the result of fixing all of them.
- **Decision record:** what the system decided, what the check found and what the expert did. If the case or its result changes afterwards, the decision stays in the history but no longer counts. The expert's note is shown in the expert's view only.
- **Warnings:** an unusual amount, and a reason for denial that the system left out although the stated one is true. Both are shown apart from the findings and do not change a result. A missing document alone is not a denial: the case waits for it.
- **Take a rule away:** in the "Teknik" view, remove a rule and see which results can no longer be given.
- **Try a fault:** open "Dosya bilgilerini düzenle" and choose a fault for the decision system.

Case fields are typed in, not read from documents. The record is lost when the page is closed.

## Results so far

### Faults put into the decision service on purpose

10,000 synthetic cases. Each fault was switched on alone.

| Fault | Decisions affected | Found | Not enough evidence | Missed |
|---|---:|---:|---:|---:|
| Two exceptions fit, the wrong one is applied | 1,321 | 844 | 477 | 0 |
| The date the institution joined the network is ignored | 1,045 | 1,045 | 0 | 0 |
| An agreement for one product is applied to the other | 280 | 280 | 0 | 0 |
| The parent coverage limit is overlooked | 615 | 611 | 3 | 1 |
| Rates are added instead of applied one after the other | 203 | 180 | 23 | 0 |
| A cancelled provision still counts against the limit | 530 | 484 | 46 | 0 |
| An update counts against the limit twice | 759 | 706 | 53 | 0 |
| The query and the provision apply different exceptions | 1,321 | 1,321 | 0 | 0 |
| The stated reason does not lead to the denial | 3,747 | 3,747 | 0 | 0 |
| The waiting period is not checked | 544 | 530 | 0 | 14 |
| A procedure that is not covered is approved | 276 | 265 | 0 | 11 |
| An invoice that was already processed is approved again | 151 | 151 | 0 | 0 |
| A request above the remaining limit is denied, instead of paid up to the limit | 881 | 881 | 0 | 0 |

With no fault, no decision was marked as wrong. 477 cases ended in "not enough evidence", because two exceptions could not be ordered.

All 26 missed cases were denied, and rightly so, but the service overlooked one of at least three reasons. The check removes only the reason the service stated, so another one still denies the claim.

The same runs, counted by the way the decision went wrong. With 13 faults and one run without a fault, this is 140,000 decisions:

| The decision | Wrong | Found | Not enough evidence | Missed | False alarms |
|---|---:|---:|---:|---:|---:|
| Approved, should have been denied | 1,018 | 1,018 | 0 | 0 | 0 |
| Denied, should have been approved | 681 | 681 | 0 | 0 | 0 |

A decision that went the right way with a wrong amount or a wrong reason is not in this table.

**These numbers do not show how well this would work on a real system.** The service, the rules and the faults come from the same project, so the checks know the right answer. They show that the method works and what it cannot decide. Finding every wrong approval and denial is expected here: the service and the checks read the same plan data.

### All reasons or only the first one

10,000 synthetic claims, seed 7. In 1,721 blocked claims, all the reasons could be fixed.

| Explanation | Followed | Blocked again |
|---|---:|---:|
| First reason only | 1,721 | 29 (1.7%) |
| All reasons, path re-run first | 1,721 | 0 |

In 1,723 other blocked claims at least one reason could not be fixed, and the system said so.

The zero is expected: only paths that pass the re-run are shown. The 1.7% depends on how often reasons overlap in the synthetic data, so it is **not** an estimate for real claims.

Earlier versions reported 9.2% and then 4.5%. The first counted policy renewal as a fix for a used-up limit, the second counted a waiting period that ends later. Both were wrong: a claim belongs to the policy and the date of the treatment.

A small additive model also flags unusual amounts for expert review. On a later time period of 3,000 synthetic records it caught 108 of 119 inflated amounts and flagged 154 in total. The coverage rules are plain rules, not machine learning.

### Draft module: bank customer profitability

10,000 synthetic customers, seed 7, of which 3,360 lose money. Costs and rates are invented.

| Outcome after applying the suggested steps | Customers |
|---|---:|
| All steps together are enough | 2,350 |
| Of these, the first step alone is not enough | 658 (28%) |
| All steps applied, still a loss | 838 |
| No ready fix | 172 |

This module is not part of the demo and has not been reviewed by a banking expert.

### Chapter 1: Amazon reviews

All_Beauty category of [Amazon Reviews 2023](https://amazon-reviews-2023.github.io/), 701,528 rows, split by time. The target is a rating above 3.

| Information used | Test AUC |
|---|---:|
| Review title and text | 0.973 |
| User and product history, updated with every review | 0.675 |
| Product average, frozen at the end of training | 0.569 |

- 93.2% of users wrote a single review, so there is little personal history to learn from.
- The review text is written together with the rating. A model that reads it recognizes satisfaction after the fact; it does not recommend anything.
- The average rating falls from 4.04 in the training period to 3.75 in the test period.

This is why the project moved from recommending products to explaining decisions.

The first version counted each user's and product's reviews over the whole training set. A row then counted itself and later reviews as its own history, and a new user in the test period had none. The counts now use earlier reviews only. A check by brute force on 2,000 random rows gave the same values.

| How the reviews are counted | Rows where the user's count is zero, training | Test | Test AUC, user and product counts only |
|---|---:|---:|---:|
| Over the whole training set (first version) | 0.0% | 93.9% | 0.541 |
| Earlier reviews only (now) | 92.4% | 87.7% | 0.467 |

The corrected number is lower. A model trained on these counts learns almost nothing, and the tiny weight it gives the product count points the wrong way in the test period. The 0.675 in the table above comes from earlier average ratings, not from counts. It already used earlier reviews only, so it did not change.

## How it works

```mermaid
flowchart LR
    A[Case] --> B[Decision service]
    A --> C[Rules]
    B --> D[Compare]
    C --> D
    B --> E[Run again without the reason]
    B --> F[Query and provision]
    D --> G[Result with evidence]
    E --> G
    F --> G
    G --> H[Expert decides]
```

| Part | File |
|---|---|
| Shared core: all reasons, fixes, re-run | `src/core/explain.py` |
| Shared core: the three checks and their result | `src/core/audit.py` |
| Fictional decision service with faults that can be switched on | `src/claims/decision_service.py` |
| The checks on that service, and the fault measurement | `src/claims/audit.py` |
| Claims rules, exceptions, limits and fixes | `src/claims/engine.py` |
| Rule numbers, versions and dates | `src/claims/rules.py` |
| Claims module connected to the core | `src/claims/explain.py` |
| Synthetic claims and price history | `src/claims/synthetic.py` |
| Expected amount model | `src/claims/amount_model.py` |
| Measurements | `src/claims/evaluate.py` |
| Browser demo, with a JavaScript copy of the claims engine | `demo/index.html`, `demo/engine.js` |
| Draft profitability module | `drafts/profitability.py` |
| Threshold checks: data quality, fairness, fidelity | `src/compliance/governance.py` |
| Tests that every module must pass | `tests/core/test_module_contract.py` |
| Amazon analysis | `notebooks/01_EDA_v3.6_.ipynb`, `scripts/amazon_signal_check.py` |
| User and product history without later reviews | `src/data/history.py` |

### Adding a module

A module gives the core four things: a name, a function that decides, a function that applies a fix, and the order of the fixes.

```python
from src.core.explain import Module, explain

module = Module("claims", decide, apply_fix, ("belge", "mukerrer"))
result = explain(module, case)
result.decision.reasons   # every reason
result.path               # verified, insufficient, no_path or not_needed
```

The reasoning behind this split is in [`docs/architecture/0001-shared-core.md`](docs/architecture/0001-shared-core.md).

## Where the data goes

Claims contain health data, so the project follows one rule: the core must work without sending a claim to an outside service.

- The rules, the amount model and the demo run on the user's own machine. A test checks that the demo makes no outside requests.
- No language model is used today. If one is added, for example to read documents, it has to be optional and replaceable, so that an institution can run it inside its own environment.

This is a design rule, not a statement of legal compliance.

## Reproduce the results

```bash
git clone https://github.com/nazliozgur/xae-frame.git
cd xae-frame
pip install -r requirements-claims.txt

python -m pytest tests                 # core, modules, data and model
python -m src.claims.export_demo       # prints the numbers above, writes demo/data.js
python -m tests.claims.parity          # Python and browser engines agree (needs Node.js)
```

For the Amazon tables, download `All_Beauty.jsonl` from the [dataset page](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023) and run `python scripts/amazon_signal_check.py All_Beauty.jsonl`.

## Where the v3.6 design stands

The original design was much wider than the current code. This table shows what exists today.

| v3.6 idea | Today |
|---|---|
| Separate views for experts and end users | Working in the claims demo for the expert, the manager and the administrator; the insured person gets a letter |
| "What should change?" explanations | Working in the claims demo, checked by re-running the decision |
| Data analysis and proxy labels on Amazon reviews | Done; the risk scores in the notebook need a review |
| Feature engineering | User and product history is fixed, tested and published in `src/data/history.py`. The notebook with the first version is not in this repository |
| SHAP fidelity, DiCE counterfactuals, decision tree baseline | Early code in `src/`. The SHAP check now includes the base value and has tests; the rest is untested |
| Streamlit dashboard | Removed on 1 January 2027: two of its files never existed, so it could not run. The browser demo takes its place |
| Bias and drift monitoring | Planned |
| Online feature store, automatic retraining, transfer between sectors | Postponed, not needed to answer the main question |

## Next steps

- [x] Claim rules, full explanations and browser demo on synthetic data
- [x] Work list, claim page, expert decision and history in the demo
- [x] Draft second module on the same core
- [x] Shared core moved out of the claims module, both modules pass the same tests
- [x] Threshold checks that make no compliance claim
- [x] Repair the Amazon chapter: the SHAP check, the frequency features, and the dashboard that could not run (removed)
- [ ] Look for the smallest set of fixes that is enough
- [ ] Reading claim documents and showing the evidence behind each field
- [x] The three checks on a fictional decision service, with faults switched on
- [ ] The three checks on a decision system outside this repository
- [x] Wrong approvals and wrong denials counted apart, in the core and in every module
- [x] Separate views for the expert, the manager and the administrator, on the screen only
- [ ] Login and access control on a server
- [ ] A stored decision record: the system's part in the decision and the result of the human review
- [x] Rule number, version and date shown with every result
- [ ] Consistency across rule versions and similar cases
- [ ] Bias and drift checks
- [ ] A small test with people: do they understand the explanation and act on it correctly?

## Limits

- The explanation lists every reason and asks for all of them to be fixed. Sometimes fewer would do: in 822 of the 2,350 bank customers above, a smaller set of steps was enough. In the claims module this did not happen.
- The three views separate access only on the screen. Anyone who opens the page can switch between them.
- Only one version of each rule exists. A decision from before 1 January 2026 gets "not enough evidence", because its rules are not here.
- The version is chosen by the date of the treatment. Some terms may follow the start of the policy instead; this has not been settled.
- A claim with three or more reasons for denial can hide an overlooked one, because only the stated reason is removed.
- The date an institution leaves the network is not checked.
- A wrong rule that both the institution and XAE-Frame use stays invisible. The checks compare a decision with the rules they are given.
- A hospital stay that continues past the renewal date is not modelled. Some policies pay it from the new policy.
- Synthetic data can show that the logic works. It cannot show an effect in real life.
- The insurance plan, bank costs and rules are simplified and do not represent any company's product.
- A waiting period in an explanation is never advice to delay treatment.

## References

- Phillips, P. J. et al. (2021). [Four Principles of Explainable Artificial Intelligence](https://www.nist.gov/publications/four-principles-explainable-artificial-intelligence). NIST IR 8312. Used as a guide for the design.
- [Right Reason, Wrong Advice](https://arxiv.org/abs/2611.21545) (2026), arXiv preprint. The reason for testing explanations by their outcome.
- Bilbo, L. et al. (2026). [Technical requirements for a computable payer-provider contract](https://hmpi.org/wp-content/uploads/2026/02/Appendix-Technical-Requirements-for-a-Computable-PayerProvider-Contract-Digital-Adjudication-Platform-01292026-002.pdf). A specific agreement comes before a general rule, and a log names the rule that was used.
- [Why run shadow adjudication?](https://cloudhealthoffice.com/insights/cms-0057-f/why-shadow-adjudication) A company page on re-running claims next to the main system. The work list with amounts paid too much and too little follows the same idea.
- [Colorado SB26-189](https://leg.colorado.gov/bills/sb26-189). It asks for the system's role in an adverse decision to be explained and allows a human review. The two fields in the decision record come from here. This is not a statement of compliance.
- Lundberg, S. M. and Lee, S.-I. (2017). [A Unified Approach to Interpreting Model Predictions](https://arxiv.org/abs/1705.07874). NeurIPS.
- Hou, Y. et al. (2024). [Bridging Language and Items for Retrieval and Recommendation](https://arxiv.org/abs/2403.03952). Source of the Amazon Reviews 2023 dataset.
- Zinkevich, M. [Rules of Machine Learning](https://developers.google.com/machine-learning/guides/rules-of-ml). Rule 32 is about training and serving skew.

The rules this project follows are in [`docs/PRODUCT.md`](docs/PRODUCT.md), [`docs/DESIGN.md`](docs/DESIGN.md) and [`docs/SECURITY.md`](docs/SECURITY.md).

The wider reading list is in [`docs/references`](docs/references/XAI_GLOBAL_FRAMEWORK_BIBLIOGRAPHY.md).

## Contact

**Nazlı Özgür**, business analyst working on explainable AI and data
[LinkedIn](https://www.linkedin.com/in/nazliozgurr/) · [GitHub](https://github.com/nazliozgur) · nazliozgurr@icloud.com

Questions and suggestions are welcome through GitHub issues. Released under the [MIT License](LICENSE).
