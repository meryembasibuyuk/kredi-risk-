"""İhtiyaç, konut ve taşıt kredisi hesaplama (yasal sınırlar ve referans faizlerle).

Banka kararı değildir. Kaynaklar docs/veri_kaynaklari.md içinde.
"""
from __future__ import annotations

import os

import pandas as pd

import bank_matching as bm

FAIZ_YOLU = os.path.join(bm.KOK, "data", "external", "konut_tasit_faizleri.csv")
TURLER = ("İhtiyaç", "Konut", "Taşıt")
# Konut kredisinde KKDF ve BSMV yoktur.
VERGI = {"İhtiyaç": bm.VERGI_CARPANI, "Konut": 1.0, "Taşıt": bm.VERGI_CARPANI}
KONUT_AZAMI_VADE = 120

# BDDK 29.01.2026: (değer üst sınırı, A/B, C, diğer) kredi/değer oranları
KONUT_ORANLARI = [(5_000_000, 0.90, 0.80, 0.70), (7_000_000, 0.80, 0.70, 0.60), (10_000_000, 0.70, 0.60, 0.50),
                  (20_000_000, 0.50, 0.40, 0.30), (float("inf"), 0.40, 0.30, 0.20)]
ENERJI_SINIFLARI = ("A veya B", "C", "Diğer / bilmiyorum")
# (değer üst sınırı, kredi/değer oranı, azami vade)
TASIT_KADEMELERI = [(400_000, 0.70, 48), (800_000, 0.50, 36), (1_200_000, 0.30, 24), (2_000_000, 0.20, 12)]
YERLI_ELEKTRIKLI_KADEMELERI = [(2_500_000, 0.70, 48), (5_000_000, 0.50, 36), (6_500_000, 0.30, 24), (7_500_000, 0.20, 12)]


def konut_siniri(deger: float, enerji: str) -> tuple[float, int]:
    """(azami kredi tutarı, azami vade)."""
    sutun = 1 + ENERJI_SINIFLARI.index(enerji)
    oran = next(k[sutun] for k in KONUT_ORANLARI if deger <= k[0])
    return deger * oran, KONUT_AZAMI_VADE


def tasit_siniri(deger: float, yerli_elektrikli: bool = False) -> tuple[float, int]:
    """(azami kredi tutarı, azami vade); bu değerdeki araca kredi yoksa (0, 0)."""
    for ust, oran, vade in (YERLI_ELEKTRIKLI_KADEMELERI if yerli_elektrikli else TASIT_KADEMELERI):
        if deger <= ust:
            return deger * oran, vade
    return 0.0, 0


def ihtiyac_siniri(tutar: float) -> int:
    return bm.azami_vade(tutar, bm.vade_kurallari_yukle())


def faizler(tur: str) -> pd.DataFrame:
    """Sütunlar: banka, aylik_faiz_yuzde (faize göre sıralı)."""
    if tur == "İhtiyaç":
        t = bm.banka_yukle()[["banka", "referans_faiz_yuzde"]].rename(columns={"referans_faiz_yuzde": "aylik_faiz_yuzde"})
    else:
        t = pd.read_csv(FAIZ_YOLU, encoding="utf-8")
        t = t[t["tur"] == tur.lower()][["banka", "aylik_faiz_yuzde"]]
    return t.dropna().sort_values("aylik_faiz_yuzde").reset_index(drop=True)


def gelire_gore_azami(tur: str, gelir: float, mevcut_taksit: float, faiz: float, vade: int,
                     deger_siniri: float | None = None) -> float:
    """Toplam taksit gelirin yarısını aşmadan çekilebilecek yaklaşık tutar (yasal sınırlarla)."""
    taksit_siniri = max(0.0, gelir * bm.VARSAYILAN_TAKSIT_GELIR_ORANI - mevcut_taksit)
    oran = faiz * VERGI[tur]
    if tur == "İhtiyaç":
        return bm.azami_tutar(taksit_siniri, oran, vade, bm.vade_kurallari_yukle())
    r = oran / 100.0
    tutar = taksit_siniri * (1 - (1 + r) ** -vade) / r
    return min(tutar, deger_siniri) if deger_siniri is not None else tutar


def karsilastir(tur: str, tutar: float, vade: int) -> pd.DataFrame:
    satirlar = []
    for _, r in faizler(tur).iterrows():
        taksit = bm.taksit_hesapla(tutar, r["aylik_faiz_yuzde"] * VERGI[tur], vade)
        satirlar.append({"Banka": r["banka"], "Aylık faiz (%)": r["aylik_faiz_yuzde"], "Aylık taksit (TL)": round(taksit),
                         "Toplam geri ödeme (TL)": round(taksit * vade)})
    return pd.DataFrame(satirlar)
