"""Check on 10,000 claims that the browser engine and the Python engine agree."""
import json
import subprocess
import tempfile
from dataclasses import asdict
from pathlib import Path

from src.claims.audit import audit, service_with
from src.claims.decision_service import FAULTS
from src.claims.engine import decide
from src.claims.explain import explain
from src.claims.rules import RULES
from src.claims.synthetic import add_provision_fields, make_claims

claims = add_provision_fields(make_claims(10000, 21))
faults = [frozenset(), *(frozenset({f}) for f in FAULTS)]  # claim i runs with fault i % 14
left_out = [r.id for r in RULES] + [""]  # and with one rule left out, or none; every pair of the two comes up
pairs = [(faults[i % len(faults)], left_out[i // len(faults) % len(left_out)]) for i in range(len(claims))]
rows = [{**asdict(c), "service_date": c.service_date.isoformat(), "policy_start": c.policy_start.isoformat()} for c in claims]
with tempfile.TemporaryDirectory() as t:
    Path(t, "c.json").write_text(json.dumps(rows), encoding="utf-8")
    src = Path("demo/data.js").read_text(encoding="utf-8") + Path("demo/engine.js").read_text(encoding="utf-8")
    Path(t, "e.js").write_text(src + f"""
const pairs = {json.dumps([[sorted(f), r] for f, r in pairs])};
const cs = JSON.parse(require('fs').readFileSync({json.dumps(str(Path(t, 'c.json')))}));
console.log(JSON.stringify(cs.map((c, i) => {{ const [f, out] = pairs[i], a = audit(c, f, DATA.rules.filter(r => r.id !== out)), d = decide(c), e = explainPath(c, d);
  return [d.outcome, d.reasons.map(r => r.text + r.action), d.eligible, d.copay, d.payable, e.path, e.after && e.after.payable, d.eliminated, [a.result, a.difference, a.checks.map(k => [k.name, k.result, k.evidence.map(v => v[0]), k.basis.map(b => b.id), k.no_basis]), a.amount_known, a.outcome, a.unstated]]; }})));""", encoding="utf-8")
    js = json.loads(subprocess.run(["node", str(Path(t, "e.js"))], capture_output=True, text=True, check=True).stdout)
bad = []
for i, (c, j) in enumerate(zip(claims, js)):
    a = audit(c, service_with(pairs[i][0]), [r for r in RULES if r.id != pairs[i][1]])
    audited = [a.result, a.difference, [[k.name, k.result, [v[0] for v in k.evidence], [b.id for b in k.basis], list(k.no_basis)] for k in a.checks], a.amount_known, a.outcome, list(a.unstated)]
    d = decide(c); e = explain(c, d)
    p = [d.outcome, [r.text + r.action for r in d.reasons], d.eligible, d.copay, d.payable, e["path"], e["after"] and e["after"].payable]
    if p[:2] != j[:2] or p[5] != j[5] or any(abs((a or 0) - (b or 0)) > 0.011 for a, b in zip(p[2:5] + p[6:], j[2:5] + j[6:7])) \
            or [list(x) for x in d.eliminated] != j[7] or [audited[0], *audited[2:]] != [j[8][0], *j[8][2:]] or abs(audited[1] - j[8][1]) > 0.021:
        bad.append((c.id, p, j))
print(f"{len(claims)} claims, {len(bad)} differences", bad[:2])
raise SystemExit(bool(bad))
