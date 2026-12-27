"""Kredi koçu: modele göre riski en çok düşüren en fazla 3 görevi seçer.

Görevler senaryodur (nedensel etki kanıtı değildir). Geçmiş ve yaş silinip değiştirilemez; gecikme yalnızca
zaman geçtikçe ve yeni gecikme olmadıkça 6 aylık pencereden çıkar.
"""
from __future__ import annotations

from dataclasses import dataclass

from senaryo import gecikmesiz_aylar
from turkce import yuzde

_GECIKME = ["gecikme_sayisi", "en_uzun_gecikme", "son_ay_gecikme"]


@dataclass
class Gorev:
    kod: str
    baslik: str
    degisiklik: dict
    dusus_puan: float


def _tl(x: float) -> str:
    return f"{round(x / 100) * 100:,.0f}".replace(",", ".") + " TL"


def risk_hesapla(model, girdi, degisiklik: dict, duzelt=None) -> float:
    p = float(model.predict_proba(girdi.assign(**degisiklik))[0, 1])
    return float(duzelt(p)) if duzelt else p


def _adaylar(girdi, kart_limiti: float, durum: dict):
    """Mevcut duruma (önceki görevler uygulanmış) göre seçilebilecek görevler."""
    d = girdi.assign(**durum).iloc[0]
    limit, odeme = float(d["limit_kullanim_orani"]), float(d["odeme_orani"])
    if int(d["gecikme_sayisi"]) > 0:
        sonra = gecikmesiz_aylar(girdi.assign(**durum), 3).iloc[3]
        yield ("gecikmesiz", "3 ay boyunca her ödemeyi zamanında yapın", {k: int(sonra[k]) for k in _GECIKME})
    if limit > 0.3:
        hedef = max(0.3, limit - 0.3)
        yield ("borc", f"Ortalama kart borcunuzu yaklaşık {_tl(hedef * kart_limiti)} düzeyine indirin",
               {"limit_kullanim_orani": hedef})
    if odeme < 0.95:
        hedef = min(1.0, odeme + 0.3)
        yield ("odeme", f"Ekstrenin en az {yuzde(hedef * 100)} ödeyin (ayda yaklaşık {_tl(hedef * limit * kart_limiti)})",
               {"odeme_orani": hedef})


def gorevler(model, girdi, kart_limiti: float, duzelt=None, en_fazla: int = 3) -> list[Gorev]:
    """Her adımda riski en çok düşüren görevi seçer; 0,3 puandan az etkisi olan görev önerilmez."""
    secilen: list[Gorev] = []
    durum: dict = {}
    risk = risk_hesapla(model, girdi, durum, duzelt)
    while len(secilen) < en_fazla:
        kullanilan = {g.kod for g in secilen}
        denemeler = [(risk_hesapla(model, girdi, {**durum, **deg}, duzelt), kod, baslik, deg)
                     for kod, baslik, deg in _adaylar(girdi, kart_limiti, durum) if kod not in kullanilan]
        if not denemeler:
            break
        yeni, kod, baslik, deg = min(denemeler, key=lambda x: x[0])
        if (risk - yeni) * 100 < 0.3:
            break
        secilen.append(Gorev(kod, baslik, deg, (risk - yeni) * 100))
        durum.update(deg)
        risk = yeni
    return secilen
