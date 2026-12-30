import os
import sys

from streamlit.testing.v1 import AppTest

KOK = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(KOK, "src"))
import asistan  # noqa: E402
import rehber  # noqa: E402

APP = os.path.join(KOK, "app", "app.py")


def test_uygulama_sorulari_hazir_cevapla_yanitlanir():
    assert "Rehber" in asistan.yerel_cevap("Bu uygulama nasıl kullanılır?", {})
    assert "beş adımını" in asistan.yerel_cevap("Karar Rotası nedir?", {})
    assert "Gemini" in asistan.yerel_cevap("Bilgilerim saklanıyor mu?", {})
    assert "%20" in asistan.yerel_cevap("Ekstrede asgari ödeme nedir?", {})


def test_yonlendirme_ve_oneriler():
    assert asistan.yonlendirme("Konut kredisinde ne kadar çekerim?")[0] == "konut"
    assert asistan.yonlendirme("Bu uygulama NASIL KULLANILIR?")[0] == "rehber"
    assert asistan.yonlendirme("Asgari ödeme nedir?") is None
    ilk = asistan.oneri_sorular([], False)
    assert len(ilk) == 3 and ilk[0] not in asistan.oneri_sorular([ilk[0]], False)


def test_kilavuz_indirilebilir_metin():
    assert all(baslik in rehber.metin() for baslik, _ in rehber.BOLUMLER)


def test_asistan_dugmesi_ilgili_bolume_goturur():
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.chat_input[0].set_value("Taşıt kredisinde vade kaç ay?").run()
    at.button(key="yonlendir").click().run()
    assert not at.exception
    assert at.session_state["sekme"] == "🏛️ Bankalar" and at.session_state["kredi_turu"] == "Taşıt"


def test_gecikme_varsa_sure_en_az_bir_ay_sayilir():
    at = AppTest.from_file(APP, default_timeout=120).run()
    [s for s in at.slider if s.label.startswith("Son 6 ayda kaç ay")][0].set_value(3)
    at.run()
    at.button(key="karar_ver").click().run()
    assert not at.exception
    assert at.session_state["s"]["girdi"]["en_uzun_gecikme"].iloc[0] == 1
    assert any("en az 1 aydır" in w.value for w in at.warning)


def test_lime_ve_ozel_durum_sorulari():
    assert "LIME" in asistan.yerel_cevap("SHAP ve LIME ne demek?", {})
    assert "Beş özel durum" in asistan.yerel_cevap("Spesifik durumlarda nasıl davranıyor?", {})
    assert "%20" in asistan.yerel_cevap("Asgari ödeme ve limit nedir?", {})
