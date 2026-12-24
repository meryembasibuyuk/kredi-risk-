"""'Ya şöyle yaparsam?' sorularını model girdisi değişikliğine çevirir. Riski dil modeli değil, risk modeli hesaplar."""
from __future__ import annotations

import re

from senaryo import gecikmesiz_aylar

_SAYI = r"(\d{1,3}(?:\.\d{3})+|\d+)(\s*bin)?"


def cozumle(soru: str, girdi, kart_limiti: float, ort_borc: float):
    """(senaryonun açıklaması, girdi değişikliği) ya da soru bir senaryo değilse None."""
    q = soru.replace("İ", "i").replace("I", "ı").lower()
    if not re.search(r"(sam|sem|rsa|rse)\b", q):
        return None
    ay = re.search(r"(\d+)\s*ay", q)
    if ay and ("zamanında" in q or "gecik" in q):
        n = min(max(int(ay.group(1)), 1), 24)
        satir = gecikmesiz_aylar(girdi, n).iloc[n]
        alanlar = ("gecikme_sayisi", "en_uzun_gecikme", "son_ay_gecikme")
        return f"{n} ay boyunca gecikmesiz ödeme", {k: int(satir[k]) for k in alanlar}
    yuzde = re.search(r"(?:%|yüzde\s*)(\d+)", q)
    if yuzde and "öde" in q:
        oran = min(int(yuzde.group(1)) / 100, 1.0)
        return f"ekstrenin %{oran * 100:.0f}'ini ödemek", {"odeme_orani": oran}
    sayi = re.search(_SAYI, q)
    if not sayi:
        return None
    tutar = int(sayi.group(1).replace(".", "")) * (1000 if sayi.group(2) else 1)
    metin = f"{tutar:,}".replace(",", ".") + " TL"
    if "öde" in q and ort_borc > 0:
        return f"her ay {metin} ödemek", {"odeme_orani": min(tutar / ort_borc, 1.0)}
    if "borc" in q or "borç" in q:
        if kart_limiti <= 0:
            return None
        return f"ortalama kart borcunun {metin} olması", {"limit_kullanim_orani": min(tutar / kart_limiti, 2.0)}
    return None
