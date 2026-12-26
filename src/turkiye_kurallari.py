"""Türkiye'deki kredi kartı kuralları (kaynaklar docs/veri_kaynaklari.md içinde).

Risk modelini etkilemez; başvuranın gerçek hayatta karşılaşacağı tutarları gösterir.
"""
from __future__ import annotations

import datetime as dt

import pandas as pd

from bank_matching import VERGI_CARPANI

DILIM_DEGISIM_TARIHI = dt.date(2027, 1, 1)


def asgari_oran(kart_limiti: float) -> float:
    """BDDK 19.11.2026: limite göre dönem borcunun asgari ödenecek payı."""
    if kart_limiti <= 100_000:
        return 0.20
    return 0.30 if kart_limiti <= 200_000 else 0.40


def azami_faiz(donem_borcu: float, tarih: dt.date | None = None) -> float:
    """TCMB azami aylık akdi faiz (%), alışveriş işlemleri. Dilim sınırları 2027 başında değişir."""
    alt, ust = (40_000, 200_000) if (tarih or dt.date.today()) >= DILIM_DEGISIM_TARIHI else (30_000, 180_000)
    if donem_borcu < alt:
        return 3.08
    return 3.58 if donem_borcu <= ust else 4.08


def limit_tavani(aylik_gelir: float, ilk_yil: bool = False) -> float:
    """Tüm kartların toplam limiti: ilk yıl gelirin 2 katı, sonrasında 4 katı."""
    return aylik_gelir * (2 if ilk_yil else 4)


def asgari_odeme_senaryosu(donem_borcu: float, kart_limiti: float, aylar: int = 12,
                           tarih: dt.date | None = None) -> pd.DataFrame:
    """Yeni harcama olmadan her ay yalnızca asgari ödenirse borç nasıl ilerler? (yaklaşık hesap)"""
    borc, satirlar = float(donem_borcu), []
    for ay in range(1, aylar + 1):
        odeme = borc * asgari_oran(kart_limiti)
        kalan = borc - odeme
        maliyet = kalan * azami_faiz(borc, tarih) / 100 * VERGI_CARPANI
        borc = kalan + maliyet
        satirlar.append({"Ay": ay, "Ödenen (TL)": round(odeme), "Faiz ve vergi (TL)": round(maliyet),
                         "Kalan borç (TL)": round(borc)})
    return pd.DataFrame(satirlar)


def ozet(kart_limiti: float, donem_borcu: float) -> str:
    """Asistana verilen kural özeti."""
    return (f"Asgari ödeme oranı %{asgari_oran(kart_limiti) * 100:.0f} (yaklaşık {donem_borcu * asgari_oran(kart_limiti):.0f} TL). "
            f"Azami aylık akdi faiz %{azami_faiz(donem_borcu)} (üzerine KKDF ve BSMV eklenir). "
            "Toplam kart limiti kuralı ilk yıl gelirin 2, sonra 4 katıdır; uygulama takvimi 24.12.2026 BDDK kararıyla esnetildi. İhtiyaç kredisinde 250.000 TL'ye kadar azami 36 ay, "
            "üstünde 24 ay. Konut ve taşıt kredisi hesapları uygulamanın Bankalar sekmesinde; konut kredisinde KKDF/BSMV yoktur, "
            "taşıtta kredi oranı ve vade aracın değerine göre azalır. Model konut ve taşıt için onay tahmini yapmaz.")
