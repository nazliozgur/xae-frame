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
let copied = ''; const navigator = { clipboard: { writeText: t => { copied = t; return Promise.resolve(); } } };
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
    assert "1 dosyada tutar hesaplanamadı" in text(p["rep"])
    row = r'<th scope="row">%s</th><td>%s</td>.*?<td class="r">Hesaplanamadı</td>'
    assert re.search(row % ("H-2049", "Yeterli kanıt yok"), p["rep"])
    assert re.search(row % ("H-2044", "Tutmuyor"), p["off"])


def text(html):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", html))


def test_the_manager_sees_wrong_approvals_and_wrong_denials_as_two_numbers():
    rep = text(pages()["lead rep"])
    assert "Yanlış onay 1 dosya" in rep and "Yanlış ret 1 dosya" in rep
    assert "Yanlış tutar 5 dosya" in rep and "Hatalı veya eksik gerekçe 2 dosya" in rep
    assert "Limit veya tutarlılık 3 dosya" in rep                 # 12 in total, each decision counted once
    assert "Kanıtı yetmeyen 1 dosya bu sayıların dışında" in rep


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


def test_an_approval_belongs_to_the_result_that_was_reviewed():
    """H-2044 is approved, then the case changes. The approval stays in the history and no longer counts."""
    p = pages("""click('main', { nx: '3' }); els.note = { value: '' }; click('main', { a: 'ok' }); out.ok = els.main.innerHTML;
const fault = value => els.main.oninput({ target: { type: 'select-one', dataset: { k: 'fault' }, value } });
const rep = () => { click('role', { role: 'lead' }); const x = els.main.innerHTML; click('role', { role: 'expert' }); return x; };
fault(''); out.changed = els.main.innerHTML; out.rep = rep();
click('main', { nx: '3' }); fault('network_date'); out.back = els.main.innerHTML; out.rep2 = rep();""")
    assert "Kararı geri al" in p["ok"]
    assert "Kararı geri al" not in p["changed"] and "Hesap değişti" in p["changed"] and "Kontrol onaylandı" in p["changed"]
    assert "Kontrol onaylandı 0" in text(p["rep"]) and "Yeniden incelenecek 1" in text(p["rep"])
    assert "Kararı geri al" in p["back"] and "Kontrol onaylandı 1" in text(p["rep2"])      # the same result is back


def test_the_note_of_the_expert_stays_in_the_expert_view():
    p = pages("""click('main', { nx: '3' }); els.note = { value: 'SECRET-NOTE' }; click('main', { a: 'ok' }); out.expert = els.main.innerHTML;
click('role', { role: 'lead' }); click('main', { f2: 'bad' }); click('main', { nx: '0' }); click('main', { nx: '1' }); out.lead = els.main.innerHTML;
click('role', { role: 'tech' }); click('nav', { go: 'logs' }); out.tech = els.main.innerHTML;""")
    assert "SECRET-NOTE" in p["expert"]
    assert "H-2044" in p["lead"] and "SECRET-NOTE" not in p["lead"] and "SECRET-NOTE" not in p["tech"]
    assert "Kontrol onaylandı, not eklendi" in text(p["tech"])


def test_next_and_previous_stay_inside_the_selection():
    p = pages("""click('role', { role: 'lead' }); click('main', { q: 'Yanlış onay' }); click('main', { nx: '0' }); out.one = els.main.innerHTML;
click('role', { role: 'lead' }); click('main', { f2: 'bad' }); click('main', { nx: '0' }); out.first = els.main.innerHTML;
click('main', { nx: '1' }); out.second = els.main.innerHTML;""")
    assert "H-2060" in p["one"] and "1 / 1" in p["one"] and p["one"].count("disabled") == 2
    assert "H-2042" in p["first"] and "1 / 12" in p["first"]
    assert "H-2044" in p["second"] and "2 / 12" in p["second"]      # H-2043 holds, so it is skipped


COPY = "click('role', { role: 'lead' }); click('main', { a: 'rcopy' }); out.%s = copied;"


def test_the_copied_table_does_not_turn_an_unknown_amount_into_zero():
    p = pages((COPY % "all") + "click('role', { role: 'tech' }); click('main', { rule: 'KURAL-05' });" + (COPY % "without"))
    rows = {k: {r.split("\t")[0]: r.split("\t")[1:6] for r in v.split("\n")} for k, v in p.items()}
    assert rows["all"]["Bulgu"] == ["Dosya", "Tutarı bilinen", "Tutarı hesaplanamayan", "Fazla hesaplanan TL", "Eksik hesaplanan TL"]
    assert rows["all"]["İstisna önceliği belirsiz"] == ["1", "0", "1", "", ""]
    assert rows["all"]["Gerekçe tutmuyor"] == ["1", "1", "0", "0", "0"]                  # a real zero stays
    assert rows["all"]["Tüm dosyalar"] == ["21", "20", "1", "5880", "1055"]
    assert rows["without"]["Yanlış iştirak oranı"] == ["1", "0", "1", "", ""]
    assert rows["without"]["Tüm dosyalar"][:3] == ["21", "7", "14"]


def test_the_report_says_how_many_decisions_could_be_checked():
    p = pages("""const rep = () => { click('role', { role: 'lead' }); return els.main.innerHTML; };
out.all = rep(); click('role', { role: 'tech' }); click('main', { rule: 'KURAL-05' }); out.less = rep();""")
    assert "Sonuç verilebilen 20 / 21" in text(p["all"]) and "Tutarı hesaplanabilen 20 / 21" in text(p["all"])
    assert "iyileşme anlamına gelmez" not in p["all"]
    assert "Sonuç verilebilen 10 / 21" in text(p["less"]) and "Tutarı hesaplanabilen 7 / 21" in text(p["less"])
    assert "iyileşme anlamına gelmez" in p["less"]
    assert re.search(r"K-301 1 0 Hesaplanamadı", text(p["all"]))


def test_decisions_can_be_filtered_by_their_amount():
    p = pages("""click('role', { role: 'lead' });
for (const k of ['diff', 'same', 'unk']) { click('main', { am: k }); out[k] = els.main.innerHTML; click('role', { role: 'lead' }); }""")
    assert {k: v.count('<tr data-i=') for k, v in p.items()} == {"diff": 7, "same": 13, "unk": 1}
    assert "H-2049" in p["unk"]


def test_the_case_opens_with_the_finding_and_the_amount_it_affects():
    p = pages("click('main', { nx: '3' }); out.bad = els.main.innerHTML; click('main', { nx: '-1' }); out.ok = els.main.innerHTML;")
    assert "<h1>Yanlış iştirak oranı</h1>" in p["bad"]
    assert "İştirak oranı: sistem %20, kurala göre %40" in text(p["bad"])
    assert "Etkilenen tutar: 1.200 TL fazla" in text(p["bad"])
    assert "<h1>Karar kurala uygun</h1>" in p["ok"]


def test_the_page_says_that_nothing_is_sent():
    assert "ödeme veya karar göndermez" in Path("demo/index.html").read_text(encoding="utf-8")


def test_an_empty_selection_can_be_cleared():
    p = pages("""click('role', { role: 'lead' }); click('main', { q: 'no such case' }); out.none = els.main.innerHTML;
click('main', { f2: 'all' }); out.all = els.main.innerHTML;""")
    assert 'data-f2="all">Filtreyi temizle' in p["none"] and p["none"].count("<tr data-i=") == 0
    assert p["all"].count("<tr data-i=") == 21


def test_the_page_says_when_it_was_last_updated():
    """The date under every page has to be at least as new as the last commit that changed the demo."""
    stamp = re.search(r'<time datetime="(\d{4}-\d\d-\d\d)T\d\d:\d\d">', Path("demo/index.html").read_text(encoding="utf-8"))
    assert stamp

    def git(*args):
        return subprocess.run(["git", *args], capture_output=True, text=True).stdout.strip()
    if git("rev-parse", "--is-shallow-repository") == "false":      # a shallow copy does not know older dates
        assert stamp[1] >= git("log", "-1", "--format=%cs", "--", "demo")


def test_each_kind_of_problem_opens_its_own_cases():
    p = pages("""for (const k of ['Yanlış tutar', 'Hatalı veya eksik gerekçe', 'Limit veya tutarlılık']) {
click('role', { role: 'lead' }); click('main', { q: k }); out[k] = els.main.innerHTML; }""")
    assert {k: v.count("<tr data-i=") for k, v in p.items()} == {"Yanlış tutar": 5, "Hatalı veya eksik gerekçe": 2, "Limit veya tutarlılık": 3}


def test_a_reason_that_was_not_written_is_a_warning_and_a_missing_document_is_not_a_denial():
    p = pages("""out.list = els.main.innerHTML; click('main', { nx: '0' }); out.case = els.main.innerHTML;
click('role', { role: 'lead' }); out.rep = els.main.innerHTML;""")
    case = text(p["case"])                                        # H-2041
    assert "Karar kurala uygun" in case and "Sistemin yazmadığı eksik: Eksik evrak" in case
    assert "Eksik evrak tek başına ret nedeni değildir" in case
    row = text(re.search(r"<tr data-i=\"0\">.*?</tr>", p["list"]).group(0))
    assert "Tutuyor" in row and "Yazılmayan neden" in row
    assert "Belge bekliyor" in text(re.search(r"<tr data-i=\"11\">.*?</tr>", p["list"]).group(0))     # H-2052, was "Ret"
    assert "12 / 21" in text(p["rep"]) and "sistem bir nedeni yazmamış: H-2041" in text(p["rep"])


def net(html):
    """The nodes of the decision graph: id -> its classes."""
    return {i: c.split() for c, i in re.findall(r'<button type="button" class="nd ([^"]*)" data-n="([^"]+)"', html)}


def test_the_graph_lights_the_way_from_the_case_to_the_wrong_field():
    html = pages("click('main', { nx: '3' }); out.x = els.main.innerHTML;")["x"]          # H-2044, copay rate
    n = net(html)
    assert "bad" in n["f:rate"] and "ok" in n["f:approved"]
    lit = {k for k, v in n.items() if "on" in v}
    assert {"r:KURAL-08", "r:KURAL-09", "i:Kurum", "f:rate", "k:rules", "s:result"} <= lit
    assert not {"r:KURAL-05", "f:approved", "i:Limit kullanımı"} & lit


def test_choosing_a_box_shows_what_it_rests_on_and_what_it_reaches():
    p = pages("""click('main', { nx: '3' }); click('main', { n: 'r:KURAL-05' }); out.a = els.main.innerHTML;
click('main', { n: 'r:KURAL-05' }); out.b = els.main.innerHTML;""")
    lit = {k for k, v in net(p["a"]).items() if "on" in v}
    assert {"i:Limit kullanımı", "f:approved", "f:payable"} <= lit and "f:rate" not in lit
    assert "KURAL-05" in re.search(r'<p class="say"[^>]*>(.*?)</p>', p["a"]).group(1)
    assert net(p["b"]) != net(p["a"])                             # a second click goes back


def test_a_rule_that_is_missing_is_visible_in_the_graph():
    p = pages("""click('role', { role: 'tech' }); click('main', { rule: 'KURAL-08' }); click('role', { role: 'expert' });
click('main', { nx: '3' }); out.x = els.main.innerHTML;""")
    assert "warn" in net(p["x"])["r:KURAL-08"] and "warn" in net(p["x"])["f:rate"]


def test_the_date_comes_first_in_the_graph_so_a_long_name_cannot_push_it_out():
    assert "18.09.2026, Küçük müdahale" in pages("click('main', { nx: '3' }); out.x = els.main.innerHTML;")["x"]


def test_every_case_draws_a_graph():
    p = pages("for (let i = 0; i < 21; i++) { click('role', { role: 'expert' }); click('main', { nx: String(i) }); out[i] = els.main.innerHTML; }")
    for html in p.values():
        n = net(html)
        assert {"s:result", "s:expert", "k:rules", "k:reason", "k:consistency"} <= set(n)
        assert "NaN" not in html and "undefined" not in html


def test_the_demo_is_dark_whatever_the_device_prefers():
    html = Path("demo/index.html").read_text(encoding="utf-8")
    assert ":root{color-scheme:dark;" in html and "data-theme" not in html


def test_the_letter_does_not_list_a_missing_document_as_a_reason_for_denial():
    letter = text(pages("click('main', { nx: '0' }); out.x = els.main.innerHTML;")["x"]).split("Sayın Deniz A.")[1]
    assert "aşağıdaki gerekçeyle" in letter and "2. Eksik evrak" not in letter
    assert "Ayrıca dosyanızda eksik evrak bulunmaktadır: Seans çizelgesi" in letter
    assert "Evrak tamamlanması bu sonucu değiştirmemektedir" in letter
