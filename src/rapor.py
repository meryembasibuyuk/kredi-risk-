"""Banka raporu düzeninde PDF kredi ön değerlendirme raporu (reportlab)."""
from __future__ import annotations

import hashlib
import io
import os
from datetime import datetime
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

_FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts")
pdfmetrics.registerFont(TTFont("Sans", os.path.join(_FONT, "LiberationSans-Regular.ttf")))
pdfmetrics.registerFont(TTFont("Sans-Bold", os.path.join(_FONT, "LiberationSans-Bold.ttf")))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold")

LACIVERT = colors.HexColor("#0B2A4A")
GRI = colors.HexColor("#5F6B78")
CIZGI = colors.HexColor("#C9D1DA")
ZEMIN = colors.HexColor("#F2F4F7")
GENISLIK = A4[0] - 30 * mm

METIN = ParagraphStyle("metin", fontName="Sans", fontSize=8.8, leading=11.5)
BASLIK = ParagraphStyle("baslik", parent=METIN, fontName="Sans-Bold", fontSize=9.5, textColor=colors.white)


def _p(metin: str) -> Paragraph:
    """Uygulama metnindeki **kalın** işaretlerini kaldırıp güvenli paragraf üretir."""
    return Paragraph(escape(metin.replace("**", "")), METIN)


def _bolum(ad: str) -> Table:
    t = Table([[Paragraph(ad, BASLIK)]], colWidths=[GENISLIK], spaceBefore=9, spaceAfter=0)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LACIVERT)]))
    return t


def _tablo(satirlar, oranlar) -> Table:
    t = Table(satirlar, colWidths=[GENISLIK * o for o in oranlar])
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Sans", 8.8), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, CIZGI),
    ] + [("BACKGROUND", (s, 0), (s, -1), ZEMIN) for s in range(0, len(oranlar), 2) if len(oranlar) > 1]))
    return t


def _ikili(ciftler) -> Table:
    """(etiket, değer) listesini dört sütunlu forma dönüştürür."""
    ciftler = list(ciftler) + [("", "")] * (len(ciftler) % 2)
    return _tablo([[*ciftler[i], *ciftler[i + 1]] for i in range(0, len(ciftler), 2)], [.28, .22, .28, .22])


class _Gosterge(Flowable):
    def __init__(self, risk, onay, red):
        super().__init__()
        self.risk, self.onay, self.red = risk, onay, red
        self.hAlign = "CENTER"

    def wrap(self, *_):
        return GENISLIK, 34

    def draw(self):
        c = self.canv
        for bas, son, renk, ad in ((0, self.onay, "#2E7D4F", "Onay"), (self.onay, self.red, "#D79B00", "İnceleme"),
                                   (self.red, 1, "#B23A3A", "Ret")):
            c.setFillColor(colors.HexColor(renk))
            c.rect(bas * GENISLIK, 13, (son - bas) * GENISLIK, 8, stroke=0, fill=1)
            c.setFillColor(GRI)
            c.setFont("Sans", 7.5)
            c.drawCentredString((bas + son) / 2 * GENISLIK, 3, f"{ad} (%{bas * 100:.0f} - %{son * 100:.0f})")
        x = min(max(self.risk, .008), .992) * GENISLIK
        c.setFillColor(LACIVERT)
        yol = c.beginPath()
        yol.moveTo(x - 5, 32)
        yol.lineTo(x + 5, 32)
        yol.lineTo(x, 22)
        yol.close()
        c.drawPath(yol, stroke=0, fill=1)


def pdf_raporu(risk: float, karar: str, renk: str, esik_onay: float, esik_red: float,
               nedenler: str, oneriler: list[str], basvuru: list[tuple[str, str]],
               gostergeler: list[tuple[str, str]], ozel_durumlar: list[str] | None = None) -> bytes:
    simdi = datetime.now(ZoneInfo("Europe/Istanbul"))
    ozet = hashlib.sha256(repr((risk, basvuru, gostergeler)).encode()).hexdigest()[:6].upper()
    rapor_no = f"KRD-{simdi:%Y%m%d}-{ozet}"

    def sayfa(c, doc):
        g, y = A4
        c.saveState()
        # filigran: belge gerçek bir banka evrakı sanılmasın
        c.setFillColor(colors.Color(0, 0, 0, alpha=0.05))
        c.translate(g / 2, y / 2)
        c.rotate(52)
        c.setFont("Sans-Bold", 54)
        c.drawCentredString(0, 0, "DEMO - RESMÎ BELGE DEĞİLDİR")
        c.restoreState()
        c.saveState()
        c.setFillColor(LACIVERT)
        c.rect(0, y - 27 * mm, g, 27 * mm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Sans-Bold", 15)
        c.drawString(15 * mm, y - 12 * mm, "KREDİ ÖN DEĞERLENDİRME RAPORU")
        c.setFont("Sans", 8.5)
        c.drawString(15 * mm, y - 18.5 * mm, "Açıklanabilir Yapay Zekâ Karar Destek Sistemi (akademik prototip)")
        c.drawRightString(g - 15 * mm, y - 12 * mm, f"Rapor No: {rapor_no}")
        c.drawRightString(g - 15 * mm, y - 18.5 * mm, f"Düzenlenme: {simdi:%d.%m.%Y %H:%M}")
        c.setStrokeColor(CIZGI)
        c.line(15 * mm, 18 * mm, g - 15 * mm, 18 * mm)
        c.setFillColor(GRI)
        c.setFont("Sans", 7)
        c.drawString(15 * mm, 13 * mm, "Bu belge bir bankaya ait değildir; kredi taahhüdü veya resmî karar niteliği taşımaz.")
        c.drawString(15 * mm, 9.5 * mm, "Model Tayvan kredi kartı verisiyle (UCI, 2005) eğitilmiştir.")
        c.drawRightString(g - 15 * mm, 9.5 * mm, f"Sayfa {doc.page}")
        c.restoreState()

    sonuc = _tablo([["Temerrüt olasılığı", "Karar önerisi", "Onay eşiği"],
                    [f"%{risk * 100:.1f}", karar, f"%{esik_onay * 100:.0f}"]], [1 / 3] * 3)
    sonuc.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.white), ("BACKGROUND", (0, 0), (-1, 0), ZEMIN),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("TEXTCOLOR", (0, 0), (-1, 0), GRI),
        ("FONT", (0, 1), (-1, 1), "Sans-Bold", 15), ("TEXTCOLOR", (1, 1), (1, 1), colors.HexColor(renk)),
        ("ROWHEIGHTS", (0, 1), (-1, 1), 26), ("TOPPADDING", (0, 1), (-1, 1), 6), ("BOTTOMPADDING", (0, 1), (-1, 1), 11),
    ]))
    akis = [_bolum("1. BAŞVURU BİLGİLERİ"), _ikili(basvuru),
            _bolum("2. DEĞERLENDİRME SONUCU"), sonuc, Spacer(1, 5), _Gosterge(risk, esik_onay, esik_red),
            _bolum("3. MODELE GİREN GÖSTERGELER"), _ikili(gostergeler),
            _bolum("4. KARARI ETKİLEYEN FAKTÖRLER"),
            _tablo([[_p(s)] for s in nedenler.split("\n\n")], [1]),
            *([_bolum("ÖZEL DURUM KURALLARI (model sonucuna ek)"), _tablo([[_p(o)] for o in ozel_durumlar], [1])]
              if ozel_durumlar else []),
            _bolum("5. ÖNERİLER"),
            _tablo([[_p(f"{i}. {o}")] for i, o in enumerate(oneriler, 1)], [1])]

    tampon = io.BytesIO()
    SimpleDocTemplate(tampon, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=31 * mm,
                      bottomMargin=22 * mm, title=f"Kredi Ön Değerlendirme Raporu {rapor_no}").build(
        akis, onFirstPage=sayfa, onLaterPages=sayfa)
    return tampon.getvalue()
