const DATA = {
 "plan": {
  "Ayakta tedavi": {
   "limit": 30000,
   "wait": 0,
   "rin": 0.2,
   "rout": 0.4,
   "docs": [
    "Fatura",
    "Reçete veya istem"
   ]
  },
  "Yatarak tedavi": {
   "limit": 500000,
   "wait": 90,
   "rin": 0.0,
   "rout": 0.2,
   "docs": [
    "Fatura",
    "Epikriz"
   ]
  },
  "Görüntüleme": {
   "limit": 40000,
   "wait": 0,
   "rin": 0.2,
   "rout": 0.4,
   "docs": [
    "Fatura",
    "Reçete veya istem",
    "Tetkik sonucu"
   ]
  },
  "Fizik tedavi": {
   "limit": 25000,
   "wait": 180,
   "rin": 0.2,
   "rout": 0.4,
   "docs": [
    "Fatura",
    "Reçete veya istem",
    "Seans çizelgesi"
   ]
  },
  "Doğum": {
   "limit": 80000,
   "wait": 365,
   "rin": 0.2,
   "rout": 0.4,
   "docs": [
    "Fatura",
    "Epikriz"
   ]
  }
 },
 "parent": {
  "Ayakta tedavi": {
   "name": "Ayakta teşhis ve tedavi",
   "limit": 60000
  },
  "Görüntüleme": {
   "name": "Ayakta teşhis ve tedavi",
   "limit": 60000
  },
  "Fizik tedavi": {
   "name": "Ayakta teşhis ve tedavi",
   "limit": 60000
  },
  "Yatarak tedavi": {
   "name": "Yatarak teşhis ve tedavi",
   "limit": 600000
  },
  "Doğum": {
   "name": "Yatarak teşhis ve tedavi",
   "limit": 600000
  }
 },
 "institutions": {
  "K-101": {
   "group": "G-1",
   "since": "2024-01-01"
  },
  "K-102": {
   "group": "G-1",
   "since": "2026-07-01"
  },
  "K-201": {
   "group": "G-2",
   "since": "2024-01-01"
  },
  "K-202": {
   "group": "G-2",
   "since": "2026-10-01"
  },
  "K-301": {
   "group": "",
   "since": "2024-01-01"
  }
 },
 "exceptions": [
  {
   "id": "IST-01",
   "scope": "kurum grubu",
   "target": "G-1",
   "product": "",
   "coverages": [
    "Ayakta tedavi",
    "Görüntüleme",
    "Fizik tedavi"
   ],
   "start": "2026-01-01",
   "end": "2026-12-31",
   "rate": 0.15,
   "priority": 20
  },
  {
   "id": "IST-02",
   "scope": "kurum",
   "target": "K-101",
   "product": "",
   "coverages": [
    "Ayakta tedavi",
    "Görüntüleme",
    "Fizik tedavi"
   ],
   "start": "2026-06-01",
   "end": "2026-12-31",
   "rate": 0.1,
   "priority": 10
  },
  {
   "id": "IST-03",
   "scope": "kurum",
   "target": "K-102",
   "product": "TSS",
   "coverages": [],
   "start": "2026-01-01",
   "end": "2026-12-31",
   "rate": 0.0,
   "priority": 10
  },
  {
   "id": "IST-04",
   "scope": "kurum grubu",
   "target": "G-2",
   "product": "",
   "coverages": [
    "Görüntüleme"
   ],
   "start": "2026-01-01",
   "end": "2026-12-31",
   "rate": 0.1,
   "priority": 20
  },
  {
   "id": "IST-05",
   "scope": "kurum grubu",
   "target": "G-2",
   "product": "",
   "coverages": [
    "Görüntüleme"
   ],
   "start": "2026-01-01",
   "end": "2026-12-31",
   "rate": 0.15,
   "priority": 30
  },
  {
   "id": "IST-06",
   "scope": "kurum",
   "target": "K-201",
   "product": "",
   "coverages": [
    "Fizik tedavi"
   ],
   "start": "2026-01-01",
   "end": "2026-09-30",
   "rate": 0.05,
   "priority": 10
  },
  {
   "id": "IST-07",
   "scope": "kurum",
   "target": "K-301",
   "product": "",
   "coverages": [
    "Ayakta tedavi"
   ],
   "start": "2026-01-01",
   "end": "2026-12-31",
   "rate": 0.05,
   "priority": 10
  },
  {
   "id": "IST-08",
   "scope": "kurum",
   "target": "K-301",
   "product": "",
   "coverages": [
    "Ayakta tedavi"
   ],
   "start": "2026-01-01",
   "end": "2026-12-31",
   "rate": 0.1,
   "priority": 10
  }
 ],
 "rules": [
  {
   "id": "KURAL-01",
   "name": "Poliçe dönemi",
   "version": "1.0",
   "valid_from": "2026-01-01",
   "valid_to": null
  },
  {
   "id": "KURAL-02",
   "name": "Teminat dışı hâller",
   "version": "1.0",
   "valid_from": "2026-01-01",
   "valid_to": null
  },
  {
   "id": "KURAL-03",
   "name": "Kişisel istisna",
   "version": "1.0",
   "valid_from": "2026-01-01",
   "valid_to": null
  },
  {
   "id": "KURAL-04",
   "name": "Bekleme süresi",
   "version": "1.0",
   "valid_from": "2026-01-01",
   "valid_to": null
  },
  {
   "id": "KURAL-05",
   "name": "Teminat ve üst teminat limiti",
   "version": "1.0",
   "valid_from": "2026-01-01",
   "valid_to": null
  },
  {
   "id": "KURAL-06",
   "name": "Mükerrer fatura",
   "version": "1.0",
   "valid_from": "2026-01-01",
   "valid_to": null
  },
  {
   "id": "KURAL-07",
   "name": "Zorunlu evrak",
   "version": "1.0",
   "valid_from": "2026-01-01",
   "valid_to": null
  },
  {
   "id": "KURAL-08",
   "name": "Network’e giriş tarihi ve plan oranı",
   "version": "1.0",
   "valid_from": "2026-01-01",
   "valid_to": null
  },
  {
   "id": "KURAL-09",
   "name": "İstisna seçme sırası",
   "version": "1.0",
   "valid_from": "2026-01-01",
   "valid_to": null
  },
  {
   "id": "KURAL-10",
   "name": "Hesap sırası",
   "version": "1.0",
   "valid_from": "2026-01-01",
   "valid_to": null
  },
  {
   "id": "KURAL-11",
   "name": "Limitten düşme, iptal ve güncelleme",
   "version": "1.0",
   "valid_from": "2026-01-01",
   "valid_to": null
  },
  {
   "id": "KURAL-12",
   "name": "Ret gerekçesinin bildirilmesi",
   "version": "1.0",
   "valid_from": "2026-01-01",
   "valid_to": null
  },
  {
   "id": "KURAL-13",
   "name": "Sorgu ile provizyonun aynı olması",
   "version": "1.0",
   "valid_from": "2026-01-01",
   "valid_to": null
  }
 ],
 "denial": {
  "police": "KURAL-01",
  "genel_istisna": "KURAL-02",
  "kisisel_istisna": "KURAL-03",
  "bekleme": "KURAL-04",
  "limit": "KURAL-05",
  "mukerrer": "KURAL-06",
  "belge": "KURAL-07"
 },
 "audit": {
  "none": {
   "affected": 0,
   "found": 0,
   "missed": 0,
   "not_enough_evidence": 477,
   "hidden": 0,
   "wrongly_passed": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  },
  "wrong_exception": {
   "affected": 1321,
   "found": 844,
   "missed": 0,
   "not_enough_evidence": 477,
   "hidden": 0,
   "wrongly_passed": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  },
  "network_date": {
   "affected": 1045,
   "found": 1045,
   "missed": 0,
   "not_enough_evidence": 477,
   "hidden": 0,
   "wrongly_passed": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  },
  "product": {
   "affected": 280,
   "found": 280,
   "missed": 0,
   "not_enough_evidence": 477,
   "hidden": 0,
   "wrongly_passed": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  },
  "parent_limit": {
   "affected": 615,
   "found": 611,
   "missed": 1,
   "not_enough_evidence": 477,
   "hidden": 43,
   "wrongly_passed": {
    "real": 304,
    "found": 304,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  },
  "added_rates": {
   "affected": 203,
   "found": 180,
   "missed": 0,
   "not_enough_evidence": 477,
   "hidden": 0,
   "wrongly_passed": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  },
  "cancelled_stays": {
   "affected": 530,
   "found": 484,
   "missed": 0,
   "not_enough_evidence": 477,
   "hidden": 0,
   "wrongly_passed": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  },
  "update_twice": {
   "affected": 759,
   "found": 706,
   "missed": 0,
   "not_enough_evidence": 477,
   "hidden": 0,
   "wrongly_passed": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  },
  "query_differs": {
   "affected": 1321,
   "found": 1321,
   "missed": 0,
   "not_enough_evidence": 0,
   "hidden": 0,
   "wrongly_passed": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  },
  "wrong_reason": {
   "affected": 3747,
   "found": 3747,
   "missed": 0,
   "not_enough_evidence": 477,
   "hidden": 0,
   "wrongly_passed": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  },
  "waiting_ignored": {
   "affected": 544,
   "found": 530,
   "missed": 14,
   "not_enough_evidence": 477,
   "hidden": 23,
   "wrongly_passed": {
    "real": 401,
    "found": 401,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  },
  "exclusion_ignored": {
   "affected": 276,
   "found": 265,
   "missed": 11,
   "not_enough_evidence": 477,
   "hidden": 5,
   "wrongly_passed": {
    "real": 190,
    "found": 190,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  },
  "duplicate_ignored": {
   "affected": 151,
   "found": 151,
   "missed": 0,
   "not_enough_evidence": 477,
   "hidden": 26,
   "wrongly_passed": {
    "real": 123,
    "found": 123,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  },
  "over_limit_denied": {
   "affected": 881,
   "found": 881,
   "missed": 0,
   "not_enough_evidence": 470,
   "hidden": 422,
   "wrongly_passed": {
    "real": 0,
    "found": 0,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   },
   "wrongly_blocked": {
    "real": 681,
    "found": 681,
    "missed": 0,
    "not_enough_evidence": 0,
    "false_alarm": 0
   }
  }
 },
 "model": {
  "procedure": {
   "Apandisit ameliyatı": 2.03685957,
   "Bel tedavisi, 10 seans": 0.14499531,
   "Diz artroskopisi": 2.28199968,
   "Diz tedavisi, 10 seans": 0.0766371,
   "Gözlem yatışı": 0.85077917,
   "Kan tahlili paketi": -1.90346328,
   "Kontrol muayenesi": -2.0856864,
   "Küçük müdahale": -0.9911504,
   "MR": -0.61804982,
   "Normal doğum": 1.59877277,
   "Safra kesesi ameliyatı": 2.1986204,
   "Sezaryen": 1.84931476,
   "Tomografi": -0.84424393,
   "Ultrason": -1.62461989,
   "Uzman muayenesi": -1.70767134
  },
  "city": {
   "Büyükşehir": 0.62452141,
   "Küçük il": 0.23966692,
   "Orta ölçekli il": 0.39890538
  },
  "hospital": {
   "A sınıfı": 0.69342781,
   "B sınıfı": 0.39807151,
   "C sınıfı": 0.1715944
  },
  "day": 0.2183485,
  "mean": 8.6143199,
  "threshold": 0.3320442
 },
 "amounts": {
  "train": 9000,
  "test": 3000,
  "inflated": 119,
  "flagged": 154,
  "caught": 108,
  "recall": 0.907563025210084,
  "precision": 0.7012987012987013,
  "median_abs_error": 0.10746156405052854
 },
 "test": {
  "claims": 10000,
  "outcomes": {
   "Onay önerisi": 5930,
   "Ret önerisi": 1879,
   "Belge bekleniyor": 1565,
   "Kısmi onay önerisi": 626
  },
  "denied": 3444,
  "multi_reason": 460,
  "single_advised": 1721,
  "single_denied_again": 29,
  "single_advised_multi": 29,
  "single_denied_again_multi": 29,
  "full_paths": {
   "yok": 1723,
   "doğrulandı": 1721
  }
 }
};
