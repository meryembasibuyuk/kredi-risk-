"""'Ya şöyle yaparsam?' sorularını model girdisi değişikliğine çevirir. Riski dil modeli değil, risk modeli hesaplar."""
from __future__ import annotations

import re

from senaryo import gecikmesiz_aylar

_SAYI = r"(\d{1,3}(?:\.\d{3})+|\d+(?:,\d+)?)(\s*bin)?"
_GECIKME = r"gecik(?!mez|meden|mesiz)|geciktir(?!mez|meden)|ödemez|ödemesem|ödeyemez|ödeyemesem|aksat(?!madan|mazsam)"


def cozumle(soru: str, girdi, kart_limiti: float, ort_borc: float):
    """(senaryonun açıklaması, girdi değişikliği) ya da soru bir senaryo değilse None."""
    q = soru.replace("İ", "i").replace("I", "ı").lower()
    if not re.search(r"(sam|sem|rsa|rse)\b", q):
        return None
    ay = re.search(r"(\d+)\s*ay", q)
    if re.search(_GECIKME, q):  # önce olumsuz durum: "gecikirsem", "ödemezsem"
        n = min(max(int(ay.group(1)), 1), 6) if ay else (6 if "hiç" in q else 1)
        s = girdi.iloc[0]
        return f"üst üste {n} ay ödeme gecikmesi", {
            "gecikme_sayisi": min(int(s["gecikme_sayisi"]) + n, 6),
            "en_uzun_gecikme": max(int(s["en_uzun_gecikme"]), n),
            "son_ay_gecikme": n}
    if "zamanında" in q or "gecik" in q:
        n = min(max(int(ay.group(1)), 1), 24) if ay else 6
        satir = gecikmesiz_aylar(girdi, n).iloc[n]
        alanlar = ("gecikme_sayisi", "en_uzun_gecikme", "son_ay_gecikme")
        return f"{n} ay boyunca gecikmesiz ödeme", {k: int(satir[k]) for k in alanlar}
    if "öde" in q:
        if "yarısını" in q:
            return "ekstrenin yarısını ödemek", {"odeme_orani": 0.5}
        if "tamamını" in q or "hepsini" in q:
            return "ekstrenin tamamını ödemek", {"odeme_orani": 1.0}
    yuzde = re.search(r"(?:%|yüzde\s*)(\d+)", q)
    if yuzde and "öde" in q:
        oran = min(int(yuzde.group(1)) / 100, 1.0)
        return f"ekstrenin %{oran * 100:.0f} kadarını ödemek", {"odeme_orani": oran}
    sayi = re.search(_SAYI, q)
    if not sayi or "kredi çek" in q or re.search(r"(alsam|çeksem)", q):  # yeni kredi, kart borcu değildir
        return None
    ham = sayi.group(1)
    deger = float(ham.replace(",", ".")) if "," in ham else float(ham.replace(".", ""))
    tutar = int(round(deger * (1000 if sayi.group(2) else 1)))
    metin = f"{tutar:,}".replace(",", ".") + " TL"
    if "öde" in q and ort_borc > 0:
        return f"her ay {metin} ödemek", {"odeme_orani": min(tutar / ort_borc, 1.0)}
    if ("borc" in q or "borç" in q) and kart_limiti > 0:
        if "azalt" in q or "düşür" in q:
            etiket, yeni = f"ortalama kart borcunu {metin} azaltmak", max(ort_borc - tutar, 0)
        elif "artır" in q or "artar" in q:
            etiket, yeni = f"ortalama kart borcunun {metin} artması", ort_borc + tutar
        else:
            etiket, yeni = f"ortalama kart borcunun {metin} olması", tutar
        return etiket, {"limit_kullanim_orani": min(yeni / kart_limiti, 2.0)}
    return None
