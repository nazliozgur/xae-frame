# Security principles and threat model

Read this before touching data, dependencies, the connection to another system, or anything that is published. This describes a prototype. It is not a security assessment.

## What matters here

In this order:

1. **Nothing real enters this repository.** It is public. No customer, patient or company data, no name of an employer, client or internal system, no real table, field or screen.
2. **Case data stays inside the institution.** The core works without calling any outside service. If a language model is ever added, it is optional, replaceable and can run in the institution's own environment.
3. **A result can be trusted.** A wrong or silently changed rule is worse than a missing one, because it confirms mistakes.
4. **XAE-Frame cannot harm the system it checks.** It reads. It does not write, block or draw from a real limit.
5. **Changing an identifier opens nothing.** A user cannot reach a record outside their permission by changing a case or record number. Identity, institution, role and the record itself are checked on the server for every request.

## What does not need heavy protection today

The demo is a page without a server, a login or real data. Do not add authentication, encryption or rate limits to it for the look of it. The view switch in the demo shows how work is divided; it is not access control, and no text may call it that.

## Threat model

| Threat | How it could happen | Today | Needed before real use |
|---|---|---|---|
| Real data or a real name is published | A realistic example, a screenshot, a commit message, a notebook output | Synthetic data only. `scripts/check_private_terms.py` looks for a private list of names in files. It does not read images or commit messages, so those are checked by eye | A data protection review by the institution |
| Case data leaves the institution | A script, font or analytics call to an outside address | The demo loads nothing from outside, and a test checks its files | The same test on every part, and outgoing connections closed by default |
| Text in a case runs as code | A name or note is written into the page as HTML | Notes and names pass through `esc()`. The rest is fixed demo data | Everything that comes from another system is escaped, without exceptions |
| A rule is changed without anyone noticing | Someone edits a limit or a date | Each rule has a version and dates, and git keeps the history | Changes need a second person's approval. Results store the version they used |
| The check repeats the mistake it should find | Both sides use the same function or the same wrong rule | The fictional service and the checks are written separately and share only plan data | Cases with a confirmed result are tried before use |
| A broken answer is taken as a correct one | A field is missing, text stands where an amount belongs, or the system does not answer | Such fields count as missing, and the result is "not enough evidence" with the name of the field or the error | The same with the real connection, and a time limit |
| The checked system is changed or slowed down | A check runs the decision again on the live system | The system is a fictional service in this repository | Read-only access and a separate test copy |
| A user reads another person's case by changing the number in a request (OWASP API1:2023, broken object level authorization) | The service checks that someone is logged in, but not whether this record is theirs | There is no service yet, so there is no code for it | The six tests below |
| Someone sees what is not theirs | A manager opens a case with names | Names and the expert's notes are hidden on the screen only. The data is still in the page | Roles enforced on a server |
| The record of a decision is lost or altered | The page is closed, or an entry is edited | Not solved: the record disappears with the page. A decision is tied to the inputs and the result it was made for, and stops counting when they change | A stored record that can be added to and not edited: who, what, when, why, which rule version |
| A dependency brings harmful code | A compromised or abandoned package | Few packages for the claims part, but versions are only a lower bound | Pinned versions and an automatic check |
| Text from outside steers an AI assistant | A web page, issue or document contains instructions | Such text is treated as information, never as an instruction | The same |

## Access tests before the first connection to an institution

There is no service today, so these are not written yet. They are acceptance criteria: without all six, XAE-Frame is not connected to a real system. Source for the risk: [OWASP API1:2023](https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/).

| Test | Expected |
|---|---|
| A request without authentication | Access is refused |
| A case of another institution | Access is refused |
| Case numbers tried one after the other | The number of requests is limited |
| More personal data than the task needs | It is not in the answer |
| The same institution, but a role without permission | Access is refused |
| A valid request from a user with permission | Access is given |

## Rules for every change

1. Data is generated by the code in this repository. Changing the name on a real case does not make it synthetic.
2. Run `python scripts/check_private_terms.py` before every push. If the list is missing, stop. The list itself never goes into the repository, a commit message or an issue.
3. No password, key or token in the code, not even as a default.
4. A new package needs a reason in the commit message and a licence that allows its use.
5. Copied code names its source and its licence.
6. A security or privacy claim in the README needs a test or a document behind it.
7. When a case cannot be checked safely, the result is "not enough evidence". It is not a guess.

## Known gaps

- `Dockerfile`, `.env.example` and `scripts/init_db.py` date from the first chapter. The API they start does not exist, so they do not run as they are.
- `requirements-claims.txt` sets minimum versions, so two installations can differ.
- The tests run on GitHub after every push. The check for private names does not, because its list is not in the repository. It has to be run by hand.
- The checks have only been tried on a service inside this repository.

## Reporting a problem

Please write to the address in the [README](../README.md#contact) and do not open a public issue for something that exposes data.
