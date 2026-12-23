"""'Kaç ayda onay alırım?' senaryosu (tahmin değil, açık varsayımlara dayalı benzetim).

Varsayımlar: her ay gecikmesiz, sabit tutar ödenir; kartla sabit tutarda yeni harcama yapılır; faiz hesaba katılmaz.
Model girdisi eğitimdekiyle aynı mantıkla son 6 ayın ortalamasından üretilir.
"""
from __future__ import annotations

import pandas as pd

from senaryo import gecikmesiz_aylar


def plan_girdileri(girdi: pd.DataFrame, kart_limiti: float, ort_borc: float, aylik_odeme: float,
                   aylik_harcama: float, ay: int = 12) -> pd.DataFrame:
    """0..ay için model girdileri. 0. satır bugünkü durumdur."""
    out = gecikmesiz_aylar(girdi, ay)
    borclar = [float(ort_borc)] * 6
    odemeler = [float(ort_borc) * float(girdi["odeme_orani"].iloc[0])] * 6
    bakiye = float(ort_borc)
    for k in range(1, ay + 1):
        toplam = bakiye + aylik_harcama
        odenen = min(float(aylik_odeme), toplam)
        bakiye = toplam - odenen
        borclar = borclar[1:] + [bakiye]
        odemeler = odemeler[1:] + [odenen]
        borc_toplam = sum(borclar)
        out.loc[k, "limit_kullanim_orani"] = min(borc_toplam / 6 / kart_limiti, 2.0) if kart_limiti > 0 else 0.0
        out.loc[k, "odeme_orani"] = min(sum(odemeler) / borc_toplam, 1.0) if borc_toplam > 0 else 1.0
    return out


def onay_plani(model, girdi, kart_limiti, ort_borc, aylik_odeme, aylik_harcama, esik_onay, duzelt=None, ay: int = 12):
    """(aylık risk tablosu, ilk onay ayı ya da None) döndürür. 90+ gün gecikme pencereden çıkmadan onay sayılmaz."""
    girdiler = plan_girdileri(girdi, kart_limiti, ort_borc, aylik_odeme, aylik_harcama, ay)
    riskler = [float(p) for p in model.predict_proba(girdiler)[:, 1]]
    if duzelt:
        riskler = [float(duzelt(p)) for p in riskler]
    tablo = pd.DataFrame({"Ay": range(ay + 1), "Risk (%)": [round(p * 100, 1) for p in riskler]})
    ilk = next((k for k, p in enumerate(riskler)
                if p < esik_onay and girdiler["en_uzun_gecikme"].iloc[k] < 3), None)
    return tablo, ilk
