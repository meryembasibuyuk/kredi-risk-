"""Sonucu rakam yerine görselle anlatan parçalar: '100 kişiden kaçı' ve müşteri sıralaması."""
from __future__ import annotations

import numpy as np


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
            f'<p>Test verisindeki müşterilerin %{oran}\'inin model riski sizinkinden yüksek.</p>'
            f'<div class="serit"><span style="width:{oran}%"></span></div>'
            '<p class="not">Kıyas grubu: Tayvan verisindeki 6.000 test müşterisi.</p></div>')
