"""The three views of the browser demo, run with Node.js on the demo's own code and a stand-in for the page."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
STAND_IN = """
const els = {}, el = () => ({ innerHTML: '', addEventListener() {}, focus() {} });
const document = { documentElement: { dataset: {} }, getElementById: i => els[i] ??= el(), querySelector: el }, window = {};
const CSS = { escape: x => x }, scrollTo = () => {}, scrollY = 0;
const click = (id, dataset) => els[id].onclick({ target: { closest: s => s === 'button' ? { dataset } : null } });
"""


STEPS = """
const keep = (role, page) => { out[role + ' ' + page] = els.main.innerHTML + els.nav.innerHTML; };
keep('expert', 'list'); click('main', { nx: '1' }); keep('expert', 'case');
click('role', { role: 'lead' }); keep('lead', 'rep'); click('main', { f2: 'bad' }); keep('lead', 'list'); click('main', { nx: '1' }); keep('lead', 'case');
click('role', { role: 'tech' }); keep('tech', 'rules'); for (const p of ['met', 'logs', 'access']) { click('nav', { go: p }); keep('tech', p); }
"""


def pages(steps=STEPS):
    html = Path("demo/index.html").read_text(encoding="utf-8")
    code = html[html.rindex("<script>") + len("<script>"):html.rindex("</script>")]
    js = "".join(Path("demo", f).read_text(encoding="utf-8") for f in ("data.js", "engine.js")) + STAND_IN + code + """
const out = {};""" + steps + """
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


def test_map_has_one_point_per_decision_and_no_names():
    rep = pages()["lead rep"]
    for scene in re.findall(r'<svg class="scene.*?</svg>', rep, re.S):
        points = re.findall(r'<g class="pt[^>]*data-i="(\d+)"[^>]*aria-label="([^"]+)"', scene)
        assert sorted(int(i) for i, _ in points) == list(range(19))
        assert sum("Tutmuyor" in t for _, t in points) == 10 and sum("Yeterli kanıt yok" in t for _, t in points) == 1
    assert rep.count('<svg class="scene') == 2   # one for wide screens, one for phones


def test_point_area_grows_with_the_difference_and_zero_is_the_smallest():
    rep = pages()["lead rep"]
    scene = re.search(r'<svg class="scene.*?</svg>', rep, re.S).group(0)
    size = {i: float(r) for i, r in re.findall(r'data-i="(\d+)" data-r="([\d.]+)"', scene)}
    assert size["9"] == max(size.values())                       # H-2050, 2,880 TL
    assert size["3"] > size["6"] > size["13"] > size["0"] == min(size.values())
    assert size["13"] > size["0"] + 1


def test_case_page_shows_what_each_result_rests_on():
    case = pages("click('main', { nx: '3' }); out.x = els.main.innerHTML;")["x"]   # H-2044, network date
    assert case.count("Dayanak: ") == 2      # rules and consistency, there is no denial to test
    assert "KURAL-08" in case and "sürüm 1.0, 01.01.2026 tarihinden beri" in case


def test_taking_a_rule_away_leaves_no_answer_and_putting_it_back_restores_it():
    p = pages("""const rep = () => { click('role', { role: 'lead' }); return els.main.innerHTML; };
out.before = rep(); click('role', { role: 'tech' }); click('main', { rule: 'KURAL-05' });
out.without = rep(); click('role', { role: 'expert' }); click('main', { nx: '1' }); out.case = els.main.innerHTML;
click('role', { role: 'tech' }); click('main', { rule: 'KURAL-05' }); out.after = rep();""")
    assert p["after"] == p["before"] != p["without"]
    assert "4.530 TL" not in p["without"] and "KURAL-05" in p["without"]
    assert "Dayanak bulunamadı: KURAL-05" in p["case"]


def test_a_risk_warning_is_not_counted_as_a_finding():
    p = pages("""click('main', { nx: '17' }); out.case = els.main.innerHTML; click('role', { role: 'lead' }); out.rep = els.main.innerHTML;""")
    assert "Risk uyarısı" in p["case"] and "kural ihlali değildir" in p["case"]
    assert "istatistiksel beklenti" in p["case"]
    assert "Risk uyarıları" in p["rep"]


def test_personal_limit_survives_changing_the_type_and_back():
    set_ = "els.main.oninput({ target: { type: 'select-one', dataset: { k: 'personal' }, value: '%s' } });"
    p = pages("click('main', { nx: '2' }); out.a = els.main.innerHTML;" + set_ % "yok" + "out.b = els.main.innerHTML;"
              + set_ % "limitli" + "out.c = els.main.innerHTML;")
    assert "kalan 90.000 TL" in p["a"] and "kalan 90.000 TL" not in p["b"] and "kalan 90.000 TL" in p["c"]


def test_an_amount_that_could_not_be_worked_out_is_not_shown_as_no_difference():
    p = pages("""click('role', { role: 'lead' }); out.rep = els.main.innerHTML;
click('role', { role: 'tech' }); click('main', { rule: 'KURAL-05' }); click('role', { role: 'lead' }); out.off = els.main.innerHTML;""")
    assert "1 dosyada tutar hesaplanamadı" in p["rep"]
    assert re.search(r'aria-label="H-2049[^"]*tutar hesaplanamadı"', p["rep"])
    assert re.search(r'aria-label="H-2044, Tutmuyor[^"]*tutar hesaplanamadı"', p["off"])
