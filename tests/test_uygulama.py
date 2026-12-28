"""Streamlit uygulamasının hatasız açıldığını ve hesaplama sonucunu gösterdiğini doğrular."""
import os
import unittest

try:
    from streamlit.testing.v1 import AppTest
except ImportError:  # streamlit kurulu değilse atla
    AppTest = None

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", "app.py")


def _tum_metin(at) -> str:
    kutular = [*at.success, *at.warning, *at.error, *at.info]
    return " ".join([*(m.value for m in at.markdown), *(k.value for k in kutular)])


@unittest.skipIf(AppTest is None, "streamlit kurulu değil")
class UygulamaTest(unittest.TestCase):
    def test_acilis_ve_hesaplama(self):
        at = AppTest.from_file(APP, default_timeout=180).run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        for profil in ("Ozel sektor calisani", "Yeni mezun"):
            at.selectbox[0].select(profil).run()
            at.button(key="karar_ver").click().run()
            self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
            metin = _tum_metin(at)
            self.assertIn("Karar önerisi", metin)
            self.assertIn("etkenler", metin)

    def test_orta_riskli_profilde_onay_yolu_gosterilir(self):
        at = AppTest.from_file(APP, default_timeout=180).run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        at.selectbox[0].select("Ozel sektor calisani").run()
        at.selectbox[1].select_index(2).run()  # Tayvan eğitim verisi oranı (uyarlama yok)
        at.button(key="karar_ver").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        self.assertIn('class="yol"', _tum_metin(at))
        self.assertTrue(len(at.download_button) > 0)

    def test_riskli_profil_model_tarafinda_onaylanmaz(self):
        at = AppTest.from_file(APP, default_timeout=180).run()
        at.selectbox[0].select("Riskli profil").run()
        at.button(key="karar_ver").click().run()
        self.assertEqual(at.session_state["s"]["ozel"].model_karari, "Manuel İnceleme")

    def test_asistan_sorusu_ve_karne_hata_vermez(self):
        at = AppTest.from_file(APP, default_timeout=180).run()
        at.button(key="karar_ver").click().run()
        at.chat_input[0].set_value("neden?").run()
        [b for b in at.button if "Karnemi" in b.label][0].click().run()
        self.assertEqual([e.message for e in at.exception], [])
        self.assertEqual(len(at.chat_message), 2)

    def test_varsayilan_turkiye_hedef_orani_ve_esik(self):
        at = AppTest.from_file(APP, default_timeout=180).run()
        self.assertIn("BDDK takip oranı", at.selectbox[1].options[0])
        at.button(key="karar_ver").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        metin = _tum_metin(at)
        self.assertIn("karar eşikleri bu orana göre hesaplandı", metin)
        self.assertEqual(len(at.exception), 0)
        self.assertTrue(any("Tayvan ve Türkiye karşılaştırması" in e.label for e in at.expander))


if __name__ == "__main__":
    unittest.main()


def test_ozel_kural_karar_degistirince_risk_dusuk_demez():
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.button(key="ornek_unutulan").click().run()
    at.button(key="karar_ver").click().run()
    assert not at.exception
    metin = " ".join(m.value for m in at.markdown)
    assert "Özel durum kuralıyla değişti" in metin
    assert "Her bilgi riskinizi" in metin


def test_uc_kredi_turu_hesaplanir():
    at = AppTest.from_file(APP, default_timeout=120).run()
    for tur in ("İhtiyaç", "Konut", "Taşıt"):
        at.session_state["kredi_turu"] = tur
        at.run()
        assert not at.exception
        assert "Aylık taksit" in [m.label for m in at.metric]
    at.number_input(key="tutar_Taşıt").set_value(800_000).run()
    assert any("En fazla" in e.value for e in at.error)


def test_asistan_ayri_sekme_degil_ve_bankalar_teklif_gosterir():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    sekmeler = [t.label for t in at.tabs]
    assert not any("Asistan" in e or "Yapay Zekâ" in e for e in sekmeler)
    assert "✅ Bana uygun mu?" in sekmeler
    assert any("En uygun 3 teklif" in m.value for m in at.markdown)


def test_sifirlama_yapay_zeka_hakkini_yenilemez():
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.session_state["yz_sayisi"] = 7
    [b for b in at.button if "sıfırla" in b.label][0].click().run()
    assert at.session_state["yz_sayisi"] == 7


def test_hizli_islem_dugmesi_bankalar_sekmesini_acar():
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.button(key="hizli_🏠 Konut kredisi").click().run()
    assert not at.exception
    assert at.session_state["sekme"] == "🏛️ Bankalar"
    assert at.session_state["kredi_turu"] == "Konut"


def test_gelire_sigmayan_kredi_otomatik_onaylanmaz():
    at = AppTest.from_file(APP, default_timeout=120).run()
    [n for n in at.number_input if n.label.startswith("Aylık net gelir (TL)")][0].set_value(0)
    at.run()
    at.button(key="karar_ver").click().run()
    assert not at.exception
    assert at.session_state["s"]["ozel"].nihai_karar == "Manuel İnceleme"
    at.button(key="bankalara_git").click().run()
    assert not at.exception
    assert at.session_state["banka_sekme"] == "✅ Bana uygun mu?"


def test_asistan_sonuc_olmadan_genel_soruyu_yanitlar():
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.chat_input[0].set_value("Asgari ödeme nedir?").run()
    assert not at.exception
    assert "%20" in at.chat_message[-1].markdown[0].value
    at.chat_input[0].set_value("neden?").run()
    assert "Karar Ver" in at.chat_message[-1].markdown[0].value


def test_tek_tik_senaryolari_sonuc_uretir():
    beklenen = {"senaryo_guvenli": "Onayla", "senaryo_riskli": "Manuel İnceleme",
                "ornek_unutulan": "Onayla", "senaryo_gelir": "Manuel İnceleme"}
    at = AppTest.from_file(APP, default_timeout=180).run()
    for anahtar, karar in beklenen.items():
        at.button(key=anahtar).click().run()
        assert not at.exception
        assert at.session_state["s"]["ozel"].nihai_karar == karar, anahtar
    assert at.session_state["s"]["istenen_tutar"] == 500_000
    at.button(key="senaryo_guvenli").click().run()
    assert at.session_state["s"]["istenen_tutar"] == 50_000


def test_karsilama_dugmeleri_ilgili_bolume_goturur():
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.button(key="rozet_kural").click().run()
    assert not at.exception
    assert at.session_state["sekme"] == "⚙️ Diğer"
    assert at.session_state["diger_sekme"] == "🇹🇷 Türkiye"
    at.button(key="rozet_banka").click().run()
    assert at.session_state["sekme"] == "🏛️ Bankalar"
