"""The rules that the checks on health insurance decisions rest on. All of them are fictional.

Numbers, versions and dates belong to the demo. In real use the institution supplies this list.
Only version 1.0 exists: a decision made before 2026 has no rule here, so it cannot be judged.
"""
from datetime import date

from src.core.audit import Basis

NAMES = {
    "KURAL-01": "Poliçe dönemi",
    "KURAL-02": "Teminat dışı hâller",
    "KURAL-03": "Kişisel istisna",
    "KURAL-04": "Bekleme süresi",
    "KURAL-05": "Teminat ve üst teminat limiti",
    "KURAL-06": "Mükerrer fatura",
    "KURAL-07": "Zorunlu evrak",
    "KURAL-08": "Network’e giriş tarihi ve plan oranı",
    "KURAL-09": "İstisna seçme sırası",
    "KURAL-10": "Hesap sırası",
    "KURAL-11": "Limitten düşme, iptal ve güncelleme",
    "KURAL-12": "Ret gerekçesinin bildirilmesi",
    "KURAL-13": "Sorgu ile provizyonun aynı olması",
}
RULES = tuple(Basis(k, "1.0", date(2026, 1, 1), name=v) for k, v in NAMES.items())
DENIAL = {"police": "KURAL-01", "genel_istisna": "KURAL-02", "kisisel_istisna": "KURAL-03", "bekleme": "KURAL-04",
          "limit": "KURAL-05", "mukerrer": "KURAL-06", "belge": "KURAL-07"}
