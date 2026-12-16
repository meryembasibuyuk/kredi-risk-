"""Poster için QR kodlar üretir (canlı demo, GitHub ve ikisini yan yana gösteren kart).

Kullanım (proje kökünden):
    python src/qr_uret.py
    python src/qr_uret.py --demo https://ornek.streamlit.app/ --github https://github.com/kullanici/repo

Çıktılar: reports/poster/qr_demo.png, qr_github.png, qr_kart.png
Gereksinim: pip install qrcode pillow (requirements-dev.txt içinde)
"""
import argparse
import os

import qrcode
from PIL import Image, ImageDraw, ImageFont
from qrcode.constants import ERROR_CORRECT_H

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CIKTI = os.path.join(KOK, "reports", "poster")
FONT = os.path.join(KOK, "assets", "fonts", "LiberationSans-Bold.ttf")
FONT_NORMAL = os.path.join(KOK, "assets", "fonts", "LiberationSans-Regular.ttf")
ON, ARKA = "#1F3A5F", "#FFFFFF"   # koyu lacivert üzerine beyaz: yüksek kontrast, kolay taranır


def qr_resmi(url: str, boyut: int = 1400) -> Image.Image:
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_H, box_size=10, border=4)  # %30 hata düzeltme, 4 modül boşluk
    qr.add_data(url)
    qr.make(fit=True)
    return qr.make_image(fill_color=ON, back_color=ARKA).convert("RGB").resize((boyut, boyut), Image.NEAREST)


def _ortala(d: ImageDraw.ImageDraw, merkez_x: int, y: int, metin: str, font, renk=ON):
    w = d.textlength(metin, font=font)
    d.text((merkez_x - w / 2, y), metin, font=font, fill=renk)


def kart(demo: str, github: str) -> Image.Image:
    qs, pad = 1200, 150
    genislik, yukseklik = 2 * qs + 3 * pad, qs + 2 * pad + 330
    img = Image.new("RGB", (genislik, yukseklik), ARKA)
    d = ImageDraw.Draw(img)
    baslik, alt = ImageFont.truetype(FONT, 110), ImageFont.truetype(FONT_NORMAL, 54)
    for i, (ad, aciklama, url) in enumerate((("Canlı demo", "Uygulamayı telefonunda dene", demo),
                                              ("Kaynak kod", "GitHub deposu", github))):
        x = pad + i * (qs + pad)
        img.paste(qr_resmi(url, qs), (x, pad))
        _ortala(d, x + qs // 2, pad + qs + 20, ad, baslik)
        _ortala(d, x + qs // 2, pad + qs + 170, aciklama, alt, "#555555")
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", default="https://kredi-risk-xai.streamlit.app/")
    ap.add_argument("--github", default="https://github.com/meryembasibuyuk/kredi-risk-")
    a = ap.parse_args()
    os.makedirs(CIKTI, exist_ok=True)
    qr_resmi(a.demo, 2400).save(os.path.join(CIKTI, "qr_demo.png"), dpi=(300, 300))
    qr_resmi(a.github, 2400).save(os.path.join(CIKTI, "qr_github.png"), dpi=(300, 300))
    kart(a.demo, a.github).save(os.path.join(CIKTI, "qr_kart.png"), dpi=(300, 300))
    print("Yazıldı:", CIKTI)


if __name__ == "__main__":
    main()
