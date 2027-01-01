"""The letter in the browser demo, run with Node.js on the demo's own code."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
NO_WAY_OUT = "Evrak tamamlanması bu sonucu değiştirmemektedir."


def letter(changes):
    page = Path("demo/index.html").read_text(encoding="utf-8")
    code = page[page.rindex("<script>") + len("<script>"):page.index("let S={")]
    js = "".join(Path("demo", f).read_text(encoding="utf-8") for f in ("data.js", "engine.js"))
    js += "\nconst document={getElementById(){},querySelector(){}},S={off:[]};\n" + code
    js += f"\nconst c={{...CASES()[0],...{json.dumps(changes)}}},d=ev(c);"
    js += "\nconst all=d.reasons.every(r=>r.fixable)?ev(run(c,byOrder(d))):null;console.log(letter(c,d,all));}"  # the page wraps its script in a block
    return subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True, encoding="utf-8").stdout


def test_fixable_and_unfixable_reasons_are_told_apart():
    text = letter({"duplicate": True, "documents": ["Fatura", "Reçete veya istem", "Seans çizelgesi"], "service_date": "2031-01-01"})
    assert "dönemin dışındadır" in text and NO_WAY_OUT not in text
    assert "2 numaralı gerekçe giderilse de 1 numaralı gerekçe nedeniyle" in text


def test_a_missing_document_is_named_but_not_as_a_reason_for_denial():
    """The owner's rule of 1 January 2027: a missing document makes a case wait, it does not deny it."""
    text = letter({"documents": [], "service_date": "2031-01-01"})
    assert "Ayrıca dosyanızda eksik evrak bulunmaktadır" in text and "2. " not in text
    assert NO_WAY_OUT in text


def test_unfixable_reason_alone_has_no_way_out():
    assert NO_WAY_OUT in letter({"service_date": "2031-01-01", "documents": ["Fatura", "Reçete veya istem", "Seans çizelgesi"]})


def test_used_up_limit_mentions_the_next_policy_only_as_information():
    text = letter({"used": 25000, "first_year": False, "documents": ["Fatura", "Reçete veya istem", "Seans çizelgesi"]})
    assert "bu talep için geçerli değildir" in text
    assert NO_WAY_OUT in text
    assert "ödenebilecek tutar" not in text
