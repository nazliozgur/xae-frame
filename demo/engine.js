// Browser version of the Python engine in src/claims. Agreement check: tests/claims/parity.py
const DAY = 864e5;
const toDate = s => new Date(s + 'T00:00:00Z');
const addDays = (s, n) => new Date(toDate(s).getTime() + n * DAY).toISOString().slice(0, 10);
const trDate = s => s.split('-').reverse().join('.');
const round2 = x => Math.round((x + Number.EPSILON) * 100) / 100;
const missingDocs = c => DATA.plan[c.coverage].docs.filter(d => !c.documents.includes(d));
const policyEnd = c => addDays(c.policy_start, 365);

function findReasons(c) {
  const p = DATA.plan[c.coverage], end = policyEnd(c), out = [];
  const add = (code, text, fixable, action) => out.push({ code, text, fixable, action });
  if (!(c.policy_start <= c.service_date && c.service_date < end))
    add('police', 'Hizmet tarihinde poliçe yürürlükte değil.', false, 'Tarih veya poliçe bilgisi hatalıysa düzeltme istenebilir.');
  if (c.excluded)
    add('genel_istisna', 'İşlem, planın genel istisnaları arasında.', false, 'Belgeyle giderilemez; itiraz varsa uzman değerlendirir.');
  if (c.personal === 'kapsam dışı')
    add('kisisel_istisna', 'Bu rahatsızlık kişisel istisnayla kapsam dışında.', false, 'Belgeyle giderilemez; itiraz varsa uzman değerlendirir.');
  const wait = addDays(c.policy_start, p.wait);
  if (c.first_year && c.service_date < wait)
    add('bekleme', `Bekleme süresi ${trDate(wait)} tarihinde doluyor.`, false, 'Sürenin sonradan dolması bu talebi etkilemez.');
  const full = c.used >= p.limit;
  if (full || c.parent_used >= DATA.parent[c.coverage].limit)
    add('limit', full ? 'Teminatın yıllık limiti dolmuş.' : 'Üst teminatın yıllık limiti dolmuş.', false, `Poliçe yenilenirse ${trDate(end)} tarihinde başlayan yeni limit bu talep için geçerli değildir.`);
  if (c.duplicate)
    add('mukerrer', 'Aynı fatura daha önce işleme alınmış.', true, 'Farklı bir hizmete aitse doğru fatura gönderilmeli.');
  const miss = missingDocs(c);
  if (miss.length)
    add('belge', `Eksik belge: ${miss.join(', ')}.`, true, `Şu belgeler tamamlanmalı: ${miss.join(', ')}.`);
  return out;
}

const inNetwork = c => c.in_network && (!DATA.institutions[c.institution] || c.service_date >= DATA.institutions[c.institution].since);
const limitLeft = c => Math.max(Math.min(DATA.plan[c.coverage].limit - c.used, DATA.parent[c.coverage].limit - c.parent_used), 0);

function chooseException(c) {
  const group = DATA.institutions[c.institution]?.group || '', fit = [], out = [];
  for (const e of DATA.exceptions) {
    if (![c.institution, group].includes(e.target)) continue;
    const why = !inNetwork(c) ? 'Kurum işlem tarihinde network’te değil'
      : e.product && e.product !== c.product ? `Yalnız ${e.product} için geçerli`
      : e.coverages.length && !e.coverages.includes(c.coverage) ? 'Bu teminat için tanımlı değil'
      : c.service_date < e.start || c.service_date > e.end ? 'İşlem tarihinde geçerli değil' : '';
    why ? out.push([e.id, why]) : fit.push(e);
  }
  if (!fit.length) return [null, out, false];
  fit.sort((a, b) => (a.scope !== 'kurum') - (b.scope !== 'kurum') || a.priority - b.priority);
  const [first, second] = fit;
  if (second && second.scope === first.scope && second.priority === first.priority)
    return [null, [...out, ...fit.map(e => [e.id, 'Kapsamı ve önceliği eşit başka istisna var'])], true];
  return [first, [...out, ...fit.slice(1).map(e => [e.id, e.scope !== first.scope ? 'Daha dar kapsamlı istisna var' : 'Öncelik numarası daha büyük'])], false];
}

function decide(c, unusual = false) {
  const p = DATA.plan[c.coverage], reasons = findReasons(c);
  const afterLimit = Math.min(c.amount, limitLeft(c));
  const eligible = c.personal === 'limitli' ? Math.min(afterLimit, c.personal_limit) : afterLimit;
  const [chosen, eliminated, undecided] = chooseException(c), rate = chosen ? chosen.rate : inNetwork(c) ? p.rin : p.rout;
  const personalShare = c.personal === 'ek katılım' ? round2(eligible * c.personal_rate) : 0;
  const copay = round2(personalShare + (eligible - personalShare) * rate), payable = reasons.length ? 0 : round2(eligible - copay);
  const outcome = reasons.length ? (reasons.every(r => r.code === 'belge') ? 'Belge bekleniyor' : 'Ret önerisi')
    : unusual || undecided ? 'Uzman incelemesi' : eligible < c.amount ? 'Kısmi onay önerisi' : 'Onay önerisi';
  return { outcome, reasons, afterLimit, eligible: round2(eligible), overLimit: round2(c.amount - eligible), rate, copay, payable, personalShare, exception: chosen ? chosen.id : '', eliminated, undecided };
}

function applyFix(c, code) {
  const p = DATA.plan[c.coverage];
  if (code === 'belge') return { ...c, documents: [...p.docs] };
  if (code === 'mukerrer') return { ...c, duplicate: false };
  return null;
}

const FIX_ORDER = ['belge', 'mukerrer'];
function follow(c, reasons) {
  if (reasons.some(r => !r.fixable)) return null;
  for (const code of reasons.map(r => r.code).sort((a, b) => FIX_ORDER.indexOf(a) - FIX_ORDER.indexOf(b))) c = applyFix(c, code);
  return decide(c);
}
function explainPath(c, d) {
  if (!d.reasons.length) return { path: 'gerekmiyor', after: null };
  const after = follow(c, d.reasons);
  return after ? { path: after.reasons.length ? 'yetersiz' : 'doğrulandı', after } : { path: 'yok', after: null };
}

function expectedAmount(c) {
  const m = DATA.model, f = [['İşlem', c.procedure, m.procedure[c.procedure]], ['Şehir', c.city, m.city[c.city]],
    ['Hastane', c.hospital, m.hospital[c.hospital]]];
  const day = (toDate(c.service_date) - toDate('2026-01-01')) / DAY;
  const log = m.mean + f.reduce((a, x) => a + x[2], 0) + m.day * day / 365;
  return { expected: Math.exp(log), upper: Math.exp(log + m.threshold), unusual: Math.log(c.amount) - log > m.threshold, factors: f };
}
// Fictional decision system, copy of src/claims/decision_service.py. `f` is the list of faults switched on.
function service(c, f = [], channel = 'provizyon') {
  const p = DATA.plan[c.coverage], on = x => f.includes(x), age = (toDate(c.service_date) - toDate(c.policy_start)) / DAY;
  let left = p.limit - c.used;
  if (!on('parent_limit')) left = Math.min(left, DATA.parent[c.coverage].limit - c.parent_used);
  const denials = [['police', age < 0 || age >= 365], ['genel_istisna', c.excluded && !on('exclusion_ignored')], ['kisisel_istisna', c.personal === 'kapsam dışı'],
    ['bekleme', c.first_year && age < p.wait && !on('waiting_ignored')], ['limit', left <= 0 || on('over_limit_denied') && c.amount > left],
    ['mukerrer', c.duplicate && !on('duplicate_ignored')], ['belge', missingDocs(c).length > 0]].filter(x => x[1]).map(x => x[0]);
  if (denials.length) {
    const reason = on('wrong_reason') && ['genel_istisna', 'bekleme', 'limit'].find(r => !denials.includes(r)) || denials[0];
    return { blocked: true, reason, payable: 0, limit_drawn: 0 };
  }
  const inst = DATA.institutions[c.institution], covered = c.in_network && (!inst || on('network_date') || inst.since <= c.service_date);
  let rate = covered ? p.rin : p.rout, exception = 'plan';
  const options = DATA.exceptions.filter(e => covered && [c.institution, inst?.group || ''].includes(e.target) && (['', c.product].includes(e.product) || on('product'))
    && (!e.coverages.length || e.coverages.includes(c.coverage)) && e.start <= c.service_date && c.service_date <= e.end)
    .sort((a, b) => a.priority + (a.scope === 'kurum' ? 0 : 1000) - b.priority - (b.scope === 'kurum' ? 0 : 1000));
  if (options.length) {
    const e = options.at(on('wrong_exception') || (on('query_differs') && channel === 'sorgu') ? -1 : 0);
    rate = e.rate; exception = e.id;
  }
  const approved = Math.min(c.amount, left, c.personal === 'limitli' ? c.personal_limit : Infinity), extra = c.personal === 'ek katılım' ? c.personal_rate : 0;
  const company = on('added_rates') ? approved * Math.max(1 - rate - extra, 0) : approved * (1 - extra) * (1 - rate);
  const cancelled = c.events.at(-1) === 'iptal';
  let drawn = cancelled && !on('cancelled_stays') ? 0 : approved;
  if (c.events.includes('güncelleme') && on('update_twice')) drawn *= 2;
  return { blocked: false, reason: '', exception, rate, approved: round2(approved), payable: cancelled ? 0 : round2(company), limit_drawn: round2(drawn) };
}

// The checks, copy of src/core/audit.py and src/claims/audit.py.
const HOLDS = 'holds', FAILS = 'does_not_hold', UNKNOWN = 'not_enough_evidence';
const RIGHT = 'right_way', PASSED = 'wrongly_passed', BLOCKED = 'wrongly_blocked', AMOUNTS = ['approved', 'payable', 'limit_drawn'];
// Only amounts may differ by one cent. For a rate, 0.01 is a whole point.
function compare(name, stated, want, amounts = []) {
  if (!want) return { name, result: UNKNOWN, evidence: [] };
  const same = (a, b, k) => typeof a === 'number' && typeof b === 'number' ? Math.abs(a - b) <= (amounts.includes(k) ? .011 : 1e-9) : a === b;
  const rows = Object.entries(want).map(([k, v]) => [k, stated[k], v]), missing = rows.filter(r => r[1] == null || r[2] == null);
  const differ = rows.filter(r => r[1] != null && r[2] != null && !same(r[1], r[2], r[0]));
  return { name, result: differ.length ? FAILS : missing.length ? UNKNOWN : HOLDS, evidence: differ.length ? differ : missing };
}
function expectedDecision(c) {
  const d = decide(c);
  if (d.reasons.length) return { blocked: true, payable: 0, limit_drawn: 0 };
  if (d.undecided) return null;
  const cancelled = c.events.at(-1) === 'iptal';
  return { blocked: false, exception: d.exception || 'plan', rate: d.rate, approved: d.eligible, payable: cancelled ? 0 : d.payable, limit_drawn: cancelled ? 0 : d.eligible };
}
function clearReason(c, code) {
  if (code === 'police') {
    const waiting = findReasons(c).some(r => r.code === 'bekleme');
    return { ...c, policy_start: addDays(c.service_date, waiting ? 0 : -364), first_year: waiting };
  }
  return { ...c, ...{ genel_istisna: { excluded: false }, kisisel_istisna: { personal: 'yok' }, bekleme: { first_year: false }, limit: { used: 0, parent_used: 0 },
    mukerrer: { duplicate: false }, belge: { documents: [...DATA.plan[c.coverage].docs] } }[code] };
}
// What a result rests on. Without exactly one version of the rule for that day, the result is "not enough evidence".
const inForce = (id, rules, day) => { const v = rules.filter(r => r.id === id && r.valid_from <= day && (!r.valid_to || day <= r.valid_to)); return v.length === 1 ? v[0] : null; };
function ground(check, needs, rules, day) {
  const fields = check.evidence.length ? check.evidence.map(e => e[0]) : Object.keys(needs);
  const found = fields.map(f => [f, (needs[f] || [f]).map(id => [id, needs[f] ? inForce(id, rules, day) : null])]);
  const known = found.filter(([, r]) => r.every(x => x[1])), evidence = check.evidence.filter(e => known.some(k => k[0] === e[0]));
  const basis = [...new Set(known.flatMap(([, r]) => r.map(x => x[1])))], no_basis = [...new Set(found.flatMap(([, r]) => r.filter(x => !x[1]).map(x => x[0])))];
  const proven = check.result === FAILS ? evidence.length > 0 : basis.length > 0 && !no_basis.length;
  return { ...check, result: proven ? check.result : UNKNOWN, evidence, basis, no_basis };
}
function outcomeOf(stated, want, ids, rules, day) {
  const r = ground(compare('outcome', { blocked: stated }, { blocked: want }), { blocked: ids }, rules, day).result;
  return r === FAILS ? (stated ? BLOCKED : PASSED) : r === HOLDS ? RIGHT : UNKNOWN;
}
function rulesBehind(c, rules) {
  const d = decide(c), only = (k, on) => on ? [k] : [];
  if (d.reasons.length) {
    const hits = d.reasons.map(r => DATA.denial[r.code]), known = hits.filter(h => inForce(h, rules, c.service_date));
    const use = known.length ? known : hits;
    return { blocked: use, payable: use, limit_drawn: use };
  }
  if (d.undecided) return { exception: ['KURAL-09'] };
  const rate = ['KURAL-08', 'KURAL-09'], approved = ['KURAL-05', ...only('KURAL-03', c.personal === 'limitli')];
  return { blocked: Object.values(DATA.denial), exception: rate, rate, approved,
    payable: [...approved, ...rate, 'KURAL-10', ...only('KURAL-03', c.personal === 'ek katılım')], limit_drawn: [...approved, 'KURAL-11'] };
}
function audit(c, f = [], rules = DATA.rules) {
  const day = c.service_date, stated = service(c, f), reasons = findReasons(c).map(r => r.code);
  let want = expectedDecision(c), needs = rulesBehind(c, rules);
  const denialRules = needs.blocked || Object.values(DATA.denial);
  if (stated.blocked && !reasons.length) {
    want = want || { blocked: false };
    needs = { ...Object.fromEntries(Object.keys(want).map(k => [k, [...(needs[k] || []), ...denialRules]])), blocked: denialRules };
  }
  const checks = [ground(compare('rules', stated, want, AMOUNTS), needs, rules, day)];
  if (stated.blocked) {
    const only = findReasons(c).filter(r => r.code !== stated.reason).reduce((x, r) => clearReason(x, r.code), c), fixed = clearReason(c, stated.reason);
    const left = findReasons(fixed).map(r => DATA.denial[r.code]), own = ['KURAL-12', DATA.denial[stated.reason]];
    const evidence = [['blocked_with_reason_only', service(only, f).blocked, true], ['blocked_without_reason', service(clearReason(only, stated.reason), f).blocked, false],
      ['blocked_after_fix', service(fixed, f).blocked, left.length > 0], ['reason_given_by_rules', reasons.includes(stated.reason), true]].filter(e => e[1] !== e[2]);
    checks.push(ground({ name: 'reason', result: evidence.length ? FAILS : HOLDS, evidence },
      { blocked_with_reason_only: own, blocked_without_reason: own, reason_given_by_rules: own, blocked_after_fix: [...own, ...left] }, rules, day));
  }
  const q = service(c, f, 'sorgu'), same = ['blocked', 'exception', 'payable'].filter(k => k in q);
  checks.push(ground(compare('consistency', stated, Object.fromEntries(same.map(k => [k, q[k]])), AMOUNTS), Object.fromEntries(same.map(k => [k, ['KURAL-13']])), rules, day));
  const all = checks.map(x => x.result), result = all.includes(FAILS) ? FAILS : all.includes(UNKNOWN) ? UNKNOWN : HOLDS;
  const paid = checks[0].evidence.find(e => e[0] === 'payable');
  return { result, checks, stated, want, needs: { ...needs, blocked: denialRules }, unstated: stated.blocked ? reasons.filter(r => r !== stated.reason && inForce(DATA.denial[r], rules, day)) : [], outcome: outcomeOf(stated.blocked, reasons.length > 0, denialRules, rules, day),
    amount_known: !!want && 'payable' in want && needs.payable.every(id => inForce(id, rules, day)), difference: paid ? round2(paid[1] - paid[2]) : 0 };
}
if (typeof module !== 'undefined') module.exports = { decide, explainPath, follow, expectedAmount };
