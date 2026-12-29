import os
import sys
import xml.dom.minidom

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import pusula  # noqa: E402


def test_cizimler_gecerli_svg():
    for svg in (pusula.logo_svg(), pusula.suslu_pusula_svg(),
                pusula.kadran_svg(0.42, "Manuel İnceleme", 0.2, 0.6), pusula.kadran_svg(1.0, "Reddet", 0.05, 0.05)):
        xml.dom.minidom.parseString(svg)


def test_ibre_acisi_sinirlar_icinde():
    assert pusula.aci(0) == -135 and pusula.aci(0.5) == 0 and pusula.aci(1) == 135
    assert pusula.aci(-1) == -135 and pusula.aci(2) == 135


def test_rota_kural_degisikligini_gosterir():
    adimlar = pusula.rota_adimlari(0.7, "Reddet", "Manuel İnceleme", ["Unutulan küçük borç"], "Orta")
    assert len(adimlar) == 5
    assert "Reddet → Manuel İnceleme" in adimlar[2][1]
    assert adimlar[-1][1] == "Manuel İnceleme"
    assert "Özel durum yok" in pusula.rota_adimlari(0.1, "Onayla", "Onayla", [], "Yüksek")[2][1]


def test_rota_html_kacislanir():
    assert "<script>" not in pusula.rota_html([("<script>", "x", "#000")])
