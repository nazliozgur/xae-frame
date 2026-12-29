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
    assert "5.880 TL" in p["lead rep"] and "1.055 TL" in p["lead rep"]
    assert "uyarı eşiği %10" in p["lead rep"]
    assert "IST-07 ile IST-08 çakışıyor" in p["tech rules"]


def tiles(rep, kind="wide"):
    """The boxes of the difference chart: case index -> (label, left, top, width, height in percent)."""
    chart = re.search(rf'<div class="tiles {kind}".*?</ul></div>', rep, re.S).group(0)
    found = re.findall(r'data-i="(\d+)" aria-label="([^"]+)" style="left:([\d.]+)%;top:([\d.]+)%;width:([\d.]+)%;height:([\d.]+)%"', chart)
    return {int(i): (label, *map(float, box)) for i, label, *box in found}


@pytest.mark.parametrize("kind", ["wide", "tall"])   # one for wide screens, one for phones
def test_only_decisions_with_a_difference_get_a_box_and_each_box_says_what_is_wrong(kind):
    t = tiles(pages()["lead rep"], kind)
    assert {v[0] for v in t.values()} == {
        "H-2050, Limit aşılmış, 2.880 TL fazla", "H-2044, Yanlış iştirak oranı, 1.200 TL fazla",
        "H-2047, Yanlış istisna, 450 TL fazla", "H-2042, Yanlış istisna, 355 TL eksik", "H-2054, Yanlış hesap, 160 TL eksik",
        "H-2060, Yanlış onay, 1.350 TL fazla", "H-2061, Yanlış ret, 540 TL eksik"}


@pytest.mark.parametrize("kind", ["wide", "tall"])
def test_box_area_is_the_share_of_the_difference_and_boxes_do_not_overlap(kind):
    t = tiles(pages()["lead rep"], kind)
    amount = {9: 2880, 3: 1200, 6: 450, 1: 355, 13: 160, 19: 1350, 20: 540}
    for i, (_, x, y, w, h) in t.items():
        assert w * h / 10000 == pytest.approx(amount[i] / 6935, abs=0.001)
        assert x + w <= 100.01 and y + h <= 100.01
        for j, (_, a, b, c, d) in t.items():
            assert i == j or x + w <= a + .02 or a + c <= x + .02 or y + h <= b + .02 or b + d <= y + .02
    assert t[9][1] == t[9][2] == 0                                           # the largest starts top left
    assert min(t[k][2] for k in (1, 13, 20)) >= max(t[k][2] + t[k][4] for k in (9, 3, 6, 19)) - .02   # too little sits under too much


def test_large_boxes_show_both_amounts():
    rep = pages()["lead rep"]
    box = re.search(r'data-i="9".*?</button>', rep, re.S).group(0)       # H-2050
    assert "Sistem 5.580 TL<br>Kurala göre 2.700 TL" in box   # 5,580 - 2,700 = 2,880


def test_decisions_without_a_difference_are_one_line_of_numbers():
    rep = pages()["lead rep"]
    line = re.sub("<[^>]+>", "", re.search(r'<p class="rest">.*?</p>', rep, re.S).group(0))
    assert "Tutar farkı olmayan 13 karar: 8 tutuyor, 5 başka bir nedenle tutmuyor." in line
    assert "1 dosyada tutar hesaplanamadı" in line


def test_report_without_any_difference_says_so_instead_of_drawing_an_empty_chart():
    p = pages("""click('role', { role: 'tech' }); click('main', { rule: 'KURAL-05' }); click('main', { rule: 'KURAL-06' }); click('main', { rule: 'KURAL-08' });
click('role', { role: 'lead' }); out.rep = els.main.innerHTML;""")
    assert "Hesaplanabilen dosyalarda tutar farkı yok" in p["rep"] and '<div class="tiles' not in p["rep"]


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
    assert "5.880 TL" not in p["without"] and "KURAL-05" in p["without"]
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
    row = r'<th scope="row">%s</th><td>%s</td>.*?<td class="r">Hesaplanamadı</td>'
    assert re.search(row % ("H-2049", "Yeterli kanıt yok"), p["rep"])
    assert re.search(row % ("H-2044", "Tutmuyor"), p["off"])


def text(html):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", html))


def test_the_manager_sees_wrong_approvals_and_wrong_denials_as_two_numbers():
    rep = text(pages()["lead rep"])
    assert "Yanlış onay 1 dosya" in rep and "Yanlış ret 1 dosya" in rep
    assert "Diğer 10 dosyada onay veya ret doğru" in rep          # 12 in total


def test_a_number_that_cannot_be_checked_is_said_and_not_counted_as_right():
    rep = text(pages("""click('role', { role: 'tech' }); click('main', { rule: 'KURAL-06' }); click('role', { role: 'lead' });
out.x = els.main.innerHTML;""")["x"])
    assert "Yanlış onay 0 dosya" in rep and "Yanlış ret 0 dosya" in rep
    assert "onay veya retin doğruluğu kontrol edilemedi" in rep


def test_case_page_says_which_way_the_decision_went_wrong():
    p = pages("click('main', { nx: '19' }); out.a = els.main.innerHTML; click('main', { nx: '1' }); out.b = els.main.innerHTML;")
    assert "Yanlış onay. Kurala göre ret nedeni: Mükerrer fatura." in p["a"]
    assert "Yanlış ret. Kurala göre bir ret nedeni yok." in p["b"]


def test_test_results_show_both_ways_with_false_alarms():
    met = text(pages()["tech met"])
    assert "Reddedilmeliydi, onaylandı 1.018 1.018 0 0 0" in met
    assert "Onaylanmalıydı, reddedildi 681 681 0 0 0" in met


def test_the_log_keeps_the_result_of_that_moment():
    """The expert decides, then the case is changed so that the result is different. The old line must not change."""
    log = text(pages("""click('main', { nx: '3' }); els.note = { value: '' }; click('main', { a: 'ok' });
els.main.oninput({ target: { type: 'select-one', dataset: { k: 'fault' }, value: '' } });
click('role', { role: 'tech' }); click('nav', { go: 'logs' }); out.x = els.main.innerHTML;""")["x"])
    assert re.search(r"H-2044 Uzman Kontrol onaylandı Tutmuyor", log)
    assert re.search(r"H-2044 Uzman Dosya bilgisi değiştirildi Tutuyor", log)


def test_undo_returns_to_the_first_version_after_two_changes():
    p = pages("""click('main', { nx: '11' }); els.main.oninput({ target: { type: 'number', dataset: { k: 'parent_used' }, value: '1500' } });
out.a = els.main.innerHTML; click('main', { a: 'apply' }); click('main', { a: 'apply' }); out.b = els.main.innerHTML;
click('main', { a: 'undo' }); out.c = els.main.innerHTML;""")
    missing = "Eksik: Reçete veya istem"
    assert missing in p["a"] and missing not in p["b"] and missing in p["c"]
