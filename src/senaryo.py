"""Gecikmesiz ödemeye devam edilirse riskin aylara göre senaryosu (tahmin değil, varsayıma dayalı)."""
from __future__ import annotations

import pandas as pd


def gecikmesiz_aylar(girdi: pd.DataFrame, ay: int = 6) -> pd.DataFrame:
    """0..ay için model girdileri.

    Temkinli varsayım: gecikilen aylar en yakın aylardır, 6 aylık pencereden en son onlar çıkar.
    Limit kullanımı, ödeme oranı ve yaş sabit tutulur.
    """
    satirlar = []
    for k in range(ay + 1):
        s = girdi.iloc[0].copy()
        if k:
            kalan = min(int(s["gecikme_sayisi"]), max(6 - k, 0))
            s["gecikme_sayisi"] = kalan
            s["son_ay_gecikme"] = 0
            if kalan == 0:
                s["en_uzun_gecikme"] = 0
        satirlar.append(s)
    return pd.DataFrame(satirlar).reset_index(drop=True)
