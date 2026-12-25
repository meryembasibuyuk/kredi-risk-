"""Model nerede yanılıyor? Test verisinde yakalanan ve kaçan temerrütler.

"Riskli" = olasılık onay eşiğinin üstünde (otomatik onay almayan).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def grup_tablosu(y, p, gecikme_sayisi, esik: float) -> pd.DataFrame:
    """Tüm müşteriler, gecikmesi olmayanlar ve olanlar için hata oranları."""
    y, p, g = np.asarray(y), np.asarray(p), np.asarray(gecikme_sayisi)
    riskli = p >= esik
    satirlar = []
    for ad, m in (("Tüm müşteriler", np.ones(len(y), bool)), ("Gecikmesi olmayan", g == 0), ("Gecikmesi olan", g > 0)):
        temerrut, odeyen = m & (y == 1), m & (y == 0)
        satirlar.append({"Grup": ad, "Kişi": int(m.sum()),
                         "Temerrüt oranı": float(y[m].mean()) if m.any() else 0.0,
                         "Yakalanan temerrüt": float(riskli[temerrut].mean()) if temerrut.any() else 0.0,
                         "Yanlış alarm": float(riskli[odeyen].mean()) if odeyen.any() else 0.0})
    return pd.DataFrame(satirlar)


def karisiklik(y, p, esik: float) -> pd.DataFrame:
    y, riskli = np.asarray(y), np.asarray(p) >= esik
    return pd.DataFrame(
        [[int((~riskli & (y == 0)).sum()), int((riskli & (y == 0)).sum())],
         [int((~riskli & (y == 1)).sum()), int((riskli & (y == 1)).sum())]],
        index=["Gerçekte ödedi", "Gerçekte temerrüde düştü"], columns=["Model: onayla", "Model: riskli"])
