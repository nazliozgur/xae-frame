"""Decision engine for a fictional health insurance plan.

The rules follow general insurance logic and do not represent any company's
product, tables or terms. The output is a SUGGESTION; the expert decides.
Texts shown to users are in Turkish, like the demo.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple

from src.core.explain import Reason

# coverage: (annual limit, waiting days, in-network copay, out-of-network copay, required documents)
PLAN: Dict[str, Tuple[int, int, float, float, Tuple[str, ...]]] = {
    "Ayakta tedavi": (30000, 0, 0.20, 0.40, ("Fatura", "Reçete veya istem")),
    "Yatarak tedavi": (500000, 90, 0.00, 0.20, ("Fatura", "Epikriz")),
    "Görüntüleme": (40000, 0, 0.20, 0.40, ("Fatura", "Reçete veya istem", "Tetkik sonucu")),
    "Fizik tedavi": (25000, 180, 0.20, 0.40, ("Fatura", "Reçete veya istem", "Seans çizelgesi")),
    "Doğum": (80000, 365, 0.20, 0.40, ("Fatura", "Epikriz")),
}

# coverage -> (parent coverage, its annual limit). A payment uses up both limits.
PARENT: Dict[str, Tuple[str, int]] = {
    "Ayakta tedavi": ("Ayakta teşhis ve tedavi", 60000),
    "Görüntüleme": ("Ayakta teşhis ve tedavi", 60000),
    "Fizik tedavi": ("Ayakta teşhis ve tedavi", 60000),
    "Yatarak tedavi": ("Yatarak teşhis ve tedavi", 600000),
    "Doğum": ("Yatarak teşhis ve tedavi", 600000),
}
# institution -> (group, date it joined the network)
INSTITUTIONS: Dict[str, Tuple[str, date]] = {
    "K-101": ("G-1", date(2024, 1, 1)),
    "K-102": ("G-1", date(2026, 7, 1)),
    "K-201": ("G-2", date(2024, 1, 1)),
    "K-202": ("G-2", date(2026, 10, 1)),
    "K-301": ("", date(2024, 1, 1)),
}
INSTITUTION, GROUP = "kurum", "kurum grubu"


@dataclass(frozen=True)
class Exception_:
    """An "istisna": a copay rate agreed with an institution or a group that replaces the plan rate."""
    id: str
    scope: str                        # INSTITUTION is narrower than GROUP
    target: str
    product: str                      # "" means both products
    coverages: Tuple[str, ...]        # empty means all coverages
    start: date
    end: date
    rate: float
    priority: int                     # the smaller number wins between equal scopes


OUTPATIENT = ("Ayakta tedavi", "Görüntüleme", "Fizik tedavi")
EXCEPTIONS: Tuple[Exception_, ...] = (
    Exception_("IST-01", GROUP, "G-1", "", OUTPATIENT, date(2026, 1, 1), date(2026, 12, 31), 0.15, 20),
    Exception_("IST-02", INSTITUTION, "K-101", "", OUTPATIENT, date(2026, 6, 1), date(2026, 12, 31), 0.10, 10),
    Exception_("IST-03", INSTITUTION, "K-102", "TSS", (), date(2026, 1, 1), date(2026, 12, 31), 0.0, 10),
    Exception_("IST-04", GROUP, "G-2", "", ("Görüntüleme",), date(2026, 1, 1), date(2026, 12, 31), 0.10, 20),
    Exception_("IST-05", GROUP, "G-2", "", ("Görüntüleme",), date(2026, 1, 1), date(2026, 12, 31), 0.15, 30),
    Exception_("IST-06", INSTITUTION, "K-201", "", ("Fizik tedavi",), date(2026, 1, 1), date(2026, 9, 30), 0.05, 10),
    # These two cannot be ordered. The engine must say so and not guess.
    Exception_("IST-07", INSTITUTION, "K-301", "", ("Ayakta tedavi",), date(2026, 1, 1), date(2026, 12, 31), 0.05, 10),
    Exception_("IST-08", INSTITUTION, "K-301", "", ("Ayakta tedavi",), date(2026, 1, 1), date(2026, 12, 31), 0.10, 10),
)


@dataclass(frozen=True)
class Claim:
    id: str
    service_date: date
    policy_start: date
    first_year: bool
    coverage: str
    procedure: str
    amount: float
    in_network: bool
    used: float
    documents: Tuple[str, ...]
    excluded: bool = False            # procedure is under a general exclusion
    duplicate: bool = False           # the same invoice was processed before
    personal: str = "yok"             # none | excluded | limited | extra copay
    personal_limit: float = 0.0       # what is left of the personal exclusion limit
    personal_rate: float = 0.0        # copay rate of the personal exclusion
    product: str = "ÖSS"              # ÖSS or TSS
    institution: str = ""             # key of INSTITUTIONS, empty if not known
    parent_used: float = 0.0          # used part of the parent limit
    events: Tuple[str, ...] = ("provizyon",)  # then possibly "güncelleme" or "iptal"

    @property
    def policy_end(self) -> date:
        return self.policy_start + timedelta(days=365)


@dataclass
class Decision:
    outcome: str
    reasons: List[Reason]
    eligible: float
    over_limit: float
    copay_rate: float
    copay: float                      # personal_share plus the copay on what is left
    payable: float
    steps: List[Tuple[str, float]] = field(default_factory=list)
    personal_share: float = 0.0
    exception: str = ""               # id of the exception that set the rate, empty if the plan rate applies
    eliminated: List[Tuple[str, str]] = field(default_factory=list)  # (exception id, why it was not used)
    undecided: bool = False           # two exceptions fit equally well, the amount is not reliable

    @property
    def denied(self) -> bool:
        return bool(self.reasons)


def tr_date(d: date) -> str:
    return d.strftime("%d.%m.%Y")


def missing_documents(c: Claim) -> List[str]:
    return [d for d in PLAN[c.coverage][4] if d not in c.documents]


def network_since(c: Claim) -> Optional[date]:
    return INSTITUTIONS[c.institution][1] if c.institution in INSTITUTIONS else None


def in_network(c: Claim) -> bool:
    since = network_since(c)
    return c.in_network and (since is None or c.service_date >= since)


def choose_exception(c: Claim) -> Tuple[Optional[Exception_], List[Tuple[str, str]], bool]:
    """Return (exception to apply, eliminated ones with the cause, True if the order cannot be decided).

    Drop what does not fit, then prefer the narrower scope, then the smaller priority number.
    """
    group = INSTITUTIONS.get(c.institution, ("",))[0]
    fit, out = [], []
    for e in EXCEPTIONS:
        if e.target not in (c.institution, group) or not e.target:
            continue
        if not in_network(c):
            out.append((e.id, "Kurum işlem tarihinde network’te değil"))
        elif e.product and e.product != c.product:
            out.append((e.id, f"Yalnız {e.product} için geçerli"))
        elif e.coverages and c.coverage not in e.coverages:
            out.append((e.id, "Bu teminat için tanımlı değil"))
        elif not e.start <= c.service_date <= e.end:
            out.append((e.id, "İşlem tarihinde geçerli değil"))
        else:
            fit.append(e)
    if not fit:
        return None, out, False
    fit.sort(key=lambda e: (e.scope != INSTITUTION, e.priority))
    first = fit[0]
    if len(fit) > 1 and (fit[1].scope, fit[1].priority) == (first.scope, first.priority):
        return None, out + [(e.id, "Kapsamı ve önceliği eşit başka istisna var") for e in fit], True
    out += [(e.id, "Daha dar kapsamlı istisna var" if e.scope != first.scope else "Öncelik numarası daha büyük")
            for e in fit[1:]]
    return first, out, False


def find_reasons(c: Claim) -> List[Reason]:
    """Return ALL reasons that block payment; do not stop at the first one."""
    limit, waiting, *_ = PLAN[c.coverage]
    out: List[Reason] = []
    if not c.policy_start <= c.service_date < c.policy_end:
        out.append(Reason("police", "Hizmet tarihinde poliçe yürürlükte değil.", False,
                          "Tarih veya poliçe bilgisi hatalıysa düzeltme istenebilir."))
    if c.excluded:
        out.append(Reason("genel_istisna", "İşlem, planın genel istisnaları arasında.", False,
                          "Belgeyle giderilemez; itiraz varsa uzman değerlendirir."))
    if c.personal == "kapsam dışı":
        out.append(Reason("kisisel_istisna", "Bu rahatsızlık kişisel istisnayla kapsam dışında.", False,
                          "Belgeyle giderilemez; itiraz varsa uzman değerlendirir."))
    # The waiting period applies only in the first policy period.
    wait_end = c.policy_start + timedelta(days=waiting)
    if c.first_year and c.service_date < wait_end:
        out.append(Reason("bekleme", f"Bekleme süresi {tr_date(wait_end)} tarihinde doluyor.", False,
                          "Sürenin sonradan dolması bu talebi etkilemez."))
    if c.used >= limit:
        out.append(Reason("limit", "Teminatın yıllık limiti dolmuş.", False,
                          f"Poliçe yenilenirse {tr_date(c.policy_end)} tarihinde başlayan yeni limit bu talep için geçerli değildir."))
    elif c.parent_used >= PARENT[c.coverage][1]:
        out.append(Reason("limit", "Üst teminatın yıllık limiti dolmuş.", False,
                          f"Poliçe yenilenirse {tr_date(c.policy_end)} tarihinde başlayan yeni limit bu talep için geçerli değildir."))
    if c.duplicate:
        out.append(Reason("mukerrer", "Aynı fatura daha önce işleme alınmış.", True,
                          "Farklı bir hizmete aitse doğru fatura gönderilmeli."))
    miss = missing_documents(c)
    if miss:
        out.append(Reason("belge", "Eksik belge: " + ", ".join(miss) + ".", True,
                          "Şu belgeler tamamlanmalı: " + ", ".join(miss) + "."))
    return out


def decide(c: Claim, unusual: bool = False) -> Decision:
    limit, _, rate_in, rate_out, _ = PLAN[c.coverage]
    reasons = find_reasons(c)
    remaining = max(min(limit - c.used, PARENT[c.coverage][1] - c.parent_used), 0.0)
    after_limit = min(c.amount, remaining)
    eligible = min(after_limit, c.personal_limit) if c.personal == "limitli" else after_limit
    chosen, eliminated, undecided = choose_exception(c)
    rate = chosen.rate if chosen else rate_in if in_network(c) else rate_out
    # The rates are applied one after the other, they are never added.
    personal_share = round(eligible * c.personal_rate, 2) if c.personal == "ek katılım" else 0.0
    copay = round(personal_share + (eligible - personal_share) * rate, 2)
    payable = 0.0 if reasons else round(eligible - copay, 2)
    if reasons:
        outcome = "Belge bekleniyor" if all(r.code == "belge" for r in reasons) else "Ret önerisi"
    elif unusual or undecided:
        outcome = "Uzman incelemesi"
    elif eligible < c.amount:
        outcome = "Kısmi onay önerisi"
    else:
        outcome = "Onay önerisi"
    steps = [("Talep tutarı", c.amount), ("Teminat limiti sonrası", after_limit),
             ("Kişisel istisna limiti sonrası", eligible), ("Kişisel istisna katılım payı sonrası", round(eligible - personal_share, 2)),
             ("İştirak sonrası", round(eligible - copay, 2)),
             ("Ödeme önerisi", payable)]
    return Decision(outcome, reasons, round(eligible, 2), round(c.amount - eligible, 2), rate, copay, payable, steps,
                    personal_share, chosen.id if chosen else "", eliminated, undecided)


def apply_fix(c: Claim, code: str) -> Optional[Claim]:
    """Apply the change the explanation asks for. None if the reason cannot be fixed.

    A claim belongs to the policy that covers its service date, so renewal is never a fix.
    A waiting period that ends later is not a fix either: the treatment keeps its date.
    """
    if code == "belge":
        return replace(c, documents=PLAN[c.coverage][4])
    if code == "mukerrer":
        return replace(c, duplicate=False)
    return None
