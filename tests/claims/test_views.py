"""The three views of the browser demo, run with Node.js on the demo's own code and a stand-in for the page."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
STAND_IN = """
const els = {}, el = () => ({ innerHTML: '', addEventListener() {}, focus() {} });
const document = { getElementById: i => els[i] ??= el(), querySelector: el }, window = {};
const scrollTo = () => {}, scrollY = 0;
const click = (id, dataset) => els[id].onclick({ target: { closest: s => s === 'button' ? { dataset } : null } });
"""


def pages():
    html = Path("demo/index.html").read_text(encoding="utf-8")
    code = html[html.rindex("<script>") + len("<script>"):html.rindex("</script>")]
    js = "".join(Path("demo", f).read_text(encoding="utf-8") for f in ("data.js", "engine.js")) + STAND_IN + code + """
const out = {}, keep = (role, page) => { out[role + ' ' + page] = els.main.innerHTML + els.nav.innerHTML; };
keep('expert', 'list'); click('main', { nx: '1' }); keep('expert', 'case');
click('role', { role: 'lead' }); keep('lead', 'rep'); click('main', { f2: 'bad' }); keep('lead', 'list'); click('main', { nx: '1' }); keep('lead', 'case');
click('role', { role: 'tech' }); keep('tech', 'rules'); for (const p of ['met', 'logs', 'access']) { click('nav', { go: p }); keep('tech', p); }
console.log(JSON.stringify(out));"""
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True, encoding="utf-8").stdout)


NAMES = ("Deniz A.", "Rüzgâr E.", "Defne L.", "Lale D.", "Umut S.")


def test_only_the_expert_sees_names_and_can_decide():
    p = pages()
    assert all(n in p["expert list"] for n in NAMES)
    assert 'data-a="ok"' in p["expert case"] and 'id="letter"' in p["expert case"]
    for key, html in p.items():
        if not key.startswith("expert"):
            assert not [n for n in NAMES if n in html], key
            assert 'data-a="ok"' not in html and 'id="letter"' not in html, key


def test_report_shows_the_total_difference_and_technical_view_shows_the_conflict():
    p = pages()
    assert "4.530 TL" in p["lead rep"] and "515 TL" in p["lead rep"]
    assert "uyarı eşiği %10" in p["lead rep"]
    assert "IST-07 ile IST-08 çakışıyor" in p["tech rules"]
