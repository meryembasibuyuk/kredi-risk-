import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import bank_matching as bm  # noqa: E402
import kredi_hesaplama as kh  # noqa: E402


def test_tasit_kademeleri():
    assert kh.tasit_siniri(400_000) == (280_000, 48)
    assert kh.tasit_siniri(1_000_000) == (300_000, 24)
    assert kh.tasit_siniri(2_500_000) == (0.0, 0)
    assert kh.tasit_siniri(2_500_000, yerli_elektrikli=True) == (1_750_000, 48)


def test_konut_enerji_sinifina_gore():
    assert kh.konut_siniri(4_000_000, "A veya B") == (3_600_000, 120)
    assert kh.konut_siniri(6_000_000, "C")[0] == 4_200_000


def test_konutta_vergi_yok_ihtiyacta_var():
    for tur, carpan in (("Konut", 1.0), ("Taşıt", 1.3), ("İhtiyaç", 1.3)):
        r = kh.karsilastir(tur, 100_000, 24).iloc[0]
        assert r["Aylık taksit (TL)"] == round(bm.taksit_hesapla(100_000, r["Aylık faiz (%)"] * carpan, 24))


def test_odeme_plani_borcu_sifirlar():
    plan = bm.odeme_plani(50000, 3.0, 24)
    assert len(plan) == 24
    assert plan["Kalan borç (TL)"].iloc[-1] == 0
    assert abs(plan["Anapara (TL)"].sum() - 50000) < 1
    assert bm.odeme_plani(50000, 3.0, 24, vergi_carpani=1.0)["Vergi (TL)"].sum() == 0


def test_gelire_gore_tutar_taksit_sinirini_asmaz():
    for tur in kh.TURLER:
        t = kh.gelire_gore_azami(tur, 60_000, 5_000, 3.0, 24)
        assert bm.taksit_hesapla(t, 3.0 * kh.VERGI[tur], 24) <= 25_000.01
    assert kh.gelire_gore_azami("Konut", 500_000, 0, 3.0, 120, deger_siniri=900_000) == 900_000
    assert kh.gelire_gore_azami("Taşıt", 10_000, 9_000, 3.0, 12) == 0


def test_asistan_konut_ve_tasit_sorusunu_tanir():
    import asistan
    assert "enerji sınıfı" in asistan.yerel_cevap("Konut kredisi nasıl alırım?", {})
    assert "400.000" in asistan.yerel_cevap("araba almak istiyorum", {})
