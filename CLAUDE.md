# Working on XAE-Frame

Read the file that fits the change before you start:

- `docs/PRODUCT.md`: features, scope, wording
- `docs/DESIGN.md`: screens, charts, images
- `docs/SECURITY.md`: data, dependencies, connections, anything published
- `docs/architecture/`: why the code is built this way

If a request conflicts with one of these files, say so and ask the owner. Do not change the principle to fit the request.

## Before every push

```
python -m pytest tests
python -m tests.claims.parity
python scripts/check_private_terms.py
```

All three must pass. The last one needs a private list that is not in the repository. If it is missing, ask for it and do not push.

## Always

- Never write to `main`. The owner merges.
- Write the smallest change that solves the problem, with a test. The owner must be able to explain the code.
- If a change makes the README, the demo or a document wrong, fix it in the same change.
- Code, commits and documents are in English. Text on the demo screen is in Turkish.
