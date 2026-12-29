"""Kredi Pusulası'nın görsel kimliği: logo, Risk Pusulası kadranı ve Karar Rotası.

Çizimler kodla üretilen SVG'lerdir; dış görsel ya da kütüphane gerekmez. Fonksiyonlar Streamlit'ten bağımsızdır.
"""
from __future__ import annotations

import base64
import html
import math

LACIVERT, TURUNCU = "#0B2E59", "#E8590C"
YESIL, SARI, KIRMIZI = "#2E9E5B", "#E0A100", "#D64545"
KARAR_RENGI = {"Onayla": YESIL, "Manuel İnceleme": SARI, "Reddet": KIRMIZI}

# Kadran 270°'lik bir yay: %0 sol altta (-135°), %100 sağ altta (+135°); 0° yukarıyı gösterir.
BASLANGIC, TARAMA = -135.0, 270.0


def veri_adresi(svg: str) -> str:
    """SVG metnini <img> ya da CSS içinde kullanılabilecek data adresine çevirir."""
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode()


def aci(oran: float) -> float:
    """0-1 arasındaki riski kadran açısına çevirir (sınır dışı değerler kırpılır)."""
    return BASLANGIC + TARAMA * min(max(float(oran), 0.0), 1.0)


def _nokta(derece: float, r: float, merkez: float = 100.0) -> tuple[float, float]:
    a = math.radians(derece)
    return round(merkez + r * math.sin(a), 2), round(merkez - r * math.cos(a), 2)


def _yay(a1: float, a2: float, r: float, renk: str, kalinlik: float) -> str:
    if a2 - a1 < 0.01:
        return ""
    (x1, y1), (x2, y2) = _nokta(a1, r), _nokta(a2, r)
    buyuk = int(a2 - a1 > 180)
    return (f'<path d="M {x1} {y1} A {r} {r} 0 {buyuk} 1 {x2} {y2}" fill="none" stroke="{renk}" '
            f'stroke-width="{kalinlik}"/>')


def logo_svg() -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
        f'<rect width="100" height="100" rx="24" fill="{LACIVERT}"/>'
        '<circle cx="50" cy="50" r="33" fill="none" stroke="#fff" stroke-width="5"/>'
        f'<g transform="rotate(45 50 50)"><path d="M50 23 L59 50 L41 50 Z" fill="{TURUNCU}"/>'
        '<path d="M50 77 L59 50 L41 50 Z" fill="#fff"/></g>'
        f'<circle cx="50" cy="50" r="4" fill="{LACIVERT}"/></svg>'
    )


def suslu_pusula_svg() -> str:
    """Giriş alanının arka planındaki, ibresi yavaşça salınan pusula."""
    cizgiler = "".join(
        f'<path d="M {_nokta(d, 88)[0]} {_nokta(d, 88)[1]} L {_nokta(d, 80 if d % 45 == 0 else 84)[0]} '
        f'{_nokta(d, 80 if d % 45 == 0 else 84)[1]}" stroke="#fff" stroke-opacity=".55" stroke-width="1.5"/>'
        for d in range(0, 360, 9))
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
        '<style>.i{transform-origin:100px 100px;animation:s 6s ease-in-out infinite}'
        '@keyframes s{0%,100%{transform:rotate(28deg)}50%{transform:rotate(58deg)}}'
        '@media (prefers-reduced-motion:reduce){.i{animation:none;transform:rotate(45deg)}}</style>'
        '<circle cx="100" cy="100" r="92" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="2"/>'
        '<circle cx="100" cy="100" r="62" fill="#fff" fill-opacity=".06" stroke="#fff" stroke-opacity=".25"/>'
        f'{cizgiler}<g class="i"><path d="M100 34 L113 100 L87 100 Z" fill="{TURUNCU}"/>'
        '<path d="M100 166 L113 100 L87 100 Z" fill="#fff" fill-opacity=".85"/></g>'
        f'<circle cx="100" cy="100" r="7" fill="{LACIVERT}" stroke="#fff" stroke-width="3"/></svg>'
    )


def kadran_svg(risk: float, karar: str, esik_onay: float, esik_red: float) -> str:
    """Risk Pusulası: üç karar bölgesi ve riski gösteren ibre. Oranlar 0-1 arasındadır."""
    onay, red, ibre = aci(esik_onay), aci(max(esik_red, esik_onay)), aci(risk)
    cizgiler = []
    for i in range(0, 101, 5):
        d = aci(i / 100)
        (x1, y1), (x2, y2) = _nokta(d, 74), _nokta(d, 70 if i % 25 == 0 else 72)
        cizgiler.append(f'<path d="M {x1} {y1} L {x2} {y2}" stroke="#8A97AD" stroke-width="1.2"/>')
    etiketler = "".join(
        f'<text x="{_nokta(aci(i / 100), 60)[0]}" y="{_nokta(aci(i / 100), 60)[1] + 3}" font-size="8" '
        f'fill="#64748B" text-anchor="middle">{i}</text>' for i in (0, 25, 50, 75, 100))
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" font-family="sans-serif">'
        '<style>.i{transform-origin:100px 100px;animation:d 1.4s cubic-bezier(.3,1.4,.5,1) both}'
        f'@keyframes d{{from{{transform:rotate({BASLANGIC}deg)}}to{{transform:rotate({ibre:.2f}deg)}}}}'
        f'@media (prefers-reduced-motion:reduce){{.i{{animation:none;transform:rotate({ibre:.2f}deg)}}}}</style>'
        '<circle cx="100" cy="100" r="97" fill="#fff" stroke="#DCE3EF" stroke-width="2"/>'
        f'{_yay(BASLANGIC, onay, 82, YESIL, 13)}{_yay(onay, red, 82, SARI, 13)}'
        f'{_yay(red, BASLANGIC + TARAMA, 82, KIRMIZI, 13)}{"".join(cizgiler)}{etiketler}'
        f'<g class="i"><path d="M100 26 L106 100 L94 100 Z" fill="{LACIVERT}"/>'
        '<path d="M100 122 L106 100 L94 100 Z" fill="#B8C4D9"/></g>'
        f'<circle cx="100" cy="100" r="7" fill="#fff" stroke="{LACIVERT}" stroke-width="3.5"/>'
        f'<text x="100" y="158" font-size="24" font-weight="700" fill="{LACIVERT}" text-anchor="middle">'
        f'%{risk * 100:.1f}</text>'
        f'<text x="100" y="176" font-size="11" font-weight="700" fill="{KARAR_RENGI.get(karar, LACIVERT)}" '
        f'text-anchor="middle">{html.escape(karar)}</text></svg>'
    )


def rota_adimlari(risk: float, model_karari: str, nihai_karar: str, kural_adlari: list[str],
                  guven_seviyesi: str) -> list[tuple[str, str, str]]:
    """Kararın geçtiği duraklar: (başlık, açıklama, renk). Ekrandaki "Karar Rotası" bundan çizilir."""
    if model_karari != nihai_karar:
        kural = f"{', '.join(kural_adlari)}: {model_karari} → {nihai_karar}"
        kural_rengi = TURUNCU
    elif kural_adlari:
        kural, kural_rengi = f"{', '.join(kural_adlari)}: karar değişmedi", LACIVERT
    else:
        kural, kural_rengi = "Özel durum yok", LACIVERT
    return [
        ("Bilgileriniz", "Kart, ödeme ve gecikme bilgisi orana çevrildi", LACIVERT),
        ("Yapay zekâ modeli", f"Risk %{risk * 100:.1f} → {model_karari}", KARAR_RENGI.get(model_karari, LACIVERT)),
        ("Güvence kuralları", kural, kural_rengi),
        ("Güven kontrolü", f"Modelin güveni: {guven_seviyesi}", LACIVERT),
        ("Vardığınız yer", nihai_karar, KARAR_RENGI.get(nihai_karar, LACIVERT)),
    ]


def rota_html(adimlar: list[tuple[str, str, str]]) -> str:
    duraklar = "".join(
        f'<li style="--c:{renk}"><i>{no}</i><div><b>{html.escape(baslik)}</b><span>{html.escape(metin)}</span></div></li>'
        for no, (baslik, metin, renk) in enumerate(adimlar, 1))
    return f'<ol class="rota">{duraklar}</ol>'
