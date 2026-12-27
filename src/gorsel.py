"""Sonucu rakam yerine görselle anlatan parçalar: '100 kişiden kaçı' ve müşteri sıralaması."""
from __future__ import annotations

import numpy as np

from turkce import yuzde


def daha_riskli_orani(p_kisi: float, p_musteriler) -> int:
    """Test müşterilerinin yüzde kaçının riski bu kişiden yüksek (ham olasılıklar; uyarlama sıralamayı değiştirmez)."""
    return int(np.floor(float((np.asarray(p_musteriler) > p_kisi).mean()) * 100))


def yuz_kisi_html(risk: float, renk: str) -> str:
    sayi = int(round(risk * 100))
    baslik = "1'den azı" if sayi == 0 else f"yaklaşık {sayi} tanesi"
    noktalar = "".join(f'<i style="background:{renk if i < sayi else "rgba(128,128,128,.28)"}"></i>' for i in range(100))
    return (f'<div class="kutu"><p>Sizinle aynı riske sahip <b>100 kişiden {baslik}</b> ödemede temerrüde düşer.</p>'
            f'<div class="yuz" role="img" aria-label="100 kişiden {sayi} kişi işaretli">{noktalar}</div></div>')


def siralama_html(oran: int) -> str:
    return (f'<div class="kutu"><p>Kimlerden daha güvenlisiniz?</p><p class="buyuk">%{oran}</p>'
            f'<p>Test verisindeki müşterilerin {yuzde(oran, "tamlayan")} model riski sizinkinden yüksek.</p>'
            f'<div class="serit"><span style="width:{oran}%"></span></div>'
            '<p class="not">Kıyas grubu: Tayvan verisindeki 6.000 test müşterisi.</p></div>')


def etki_html(etki, adlar: dict) -> str:
    """Her bilginin riske katkısı: kırmızı sağa (artırır), yeşil sola (azaltır). etki: özellik -> olasılık katkısı."""
    puan = {a: float(v) * 100 for a, v in etki.items()}
    en_buyuk = max((abs(v) for v in puan.values()), default=0) or 1.0
    satirlar = []
    for ad, v in sorted(puan.items(), key=lambda x: -abs(x[1])):
        genislik = abs(v) / en_buyuk * 50
        renk, konum = ("#D64545", "left:50%") if v > 0 else ("#2E9E5B", "right:50%")
        yazi = f"{v:+.1f}" if abs(v) >= 0.05 else "0.0"
        satirlar.append(f'<div class="etki"><span>{adlar.get(ad, ad)}</span>'
                        f'<div class="eksen"><i style="{konum};width:{genislik:.1f}%;background:{renk}"></i></div>'
                        f'<b>{yazi}</b></div>')
    return ('<div class="kutu"><p>Her bilgi riskinizi ne kadar değiştirdi? (puan)</p>' + "".join(satirlar)
            + '<p class="not">🟥 sağa: riski artırır · 🟩 sola: riski azaltır · çubuk uzunsa etkisi büyüktür.</p></div>')
