"""Write the coefficients and results used by the demo page to demo/data.js."""
import json
from dataclasses import asdict
from pathlib import Path

from src.claims.audit import measure_faults
from src.claims.engine import EXCEPTIONS, INSTITUTIONS, PARENT, PLAN
from src.claims.evaluate import evaluate_amounts, evaluate_explanations
from src.claims.rules import DENIAL, RULES
from src.claims.synthetic import add_provision_fields, make_claims

if __name__ == "__main__":
    model, amounts = evaluate_amounts()
    data = {"plan": {k: {"limit": v[0], "wait": v[1], "rin": v[2], "rout": v[3], "docs": v[4]} for k, v in PLAN.items()},
            "parent": {k: {"name": v[0], "limit": v[1]} for k, v in PARENT.items()},
            "institutions": {k: {"group": v[0], "since": v[1].isoformat()} for k, v in INSTITUTIONS.items()},
            "exceptions": [{**asdict(e), "start": e.start.isoformat(), "end": e.end.isoformat()} for e in EXCEPTIONS],
            "rules": [{"id": r.id, "name": r.name, "version": r.version, "valid_from": r.valid_from.isoformat(),
                       "valid_to": r.valid_to and r.valid_to.isoformat()} for r in RULES],
            "denial": DENIAL,
            "audit": measure_faults(add_provision_fields(make_claims())),
            "model": model.export(), "amounts": amounts, "test": evaluate_explanations(make_claims())}
    Path("demo").mkdir(exist_ok=True)
    Path("demo/data.js").write_text("const DATA = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    print(json.dumps({"amounts": amounts, "test": data["test"], "audit": data["audit"], "model": data["model"]}, ensure_ascii=False))
