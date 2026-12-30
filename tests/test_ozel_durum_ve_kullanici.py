"""Özel durum kuralları, kullanıcı girişi ve uygulama akışı testleri."""
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import kullanici  # noqa: E402
import ozel_durumlar as od  # noqa: E402

try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", "app.py")


def _bul(karar="Reddet", **kw):
    ana = dict(karar=karar, gecikme_sayisi=1, en_uzun_gecikme=1, odeme_orani=0.95, limit_kullanim_orani=0.3,
               kart_limiti=50000, gecikmis_borc_tl=150)
    ana.update(kw)
    return od.durumlari_bul(**ana)


class OzelDurumTest(unittest.TestCase):
    def test_unutulan_kucuk_borc_reddi_manuele_ceker(self):
        r = _bul("Reddet")
        self.assertEqual(r.nihai_karar, "Manuel İnceleme")
        self.assertTrue(r.degisti)
        self.assertEqual(r.durumlar[0].kod, "unutulan_kucuk_borc")

    def test_buyuk_borc_veya_tekrarlayan_gecikme_kurali_tetiklemez(self):
        self.assertEqual(_bul("Reddet", gecikmis_borc_tl=20000).nihai_karar, "Reddet")
        self.assertEqual(_bul("Reddet", gecikme_sayisi=4).nihai_karar, "Reddet")
        self.assertEqual(_bul("Reddet", en_uzun_gecikme=3).durumlar[0].kod, "agir_gecikme")
        self.assertEqual(_bul("Reddet", odeme_orani=0.2).nihai_karar, "Reddet")
        self.assertEqual(_bul("Reddet", gecikmis_borc_tl=0).durumlar, [])

    def test_en_fazla_bir_kademe_yumusatir(self):
        self.assertEqual(_bul("Manuel İnceleme").nihai_karar, "Onayla")
        self.assertEqual(_bul("Onayla").nihai_karar, "Onayla")
        self.assertEqual(_bul("Reddet").nihai_karar, "Manuel İnceleme")  # iki kademe atlamaz

    def test_agir_gecikme_otomatik_onayi_engeller(self):
        r = _bul("Onayla", gecikme_sayisi=2, en_uzun_gecikme=3, gecikmis_borc_tl=0)
        self.assertEqual(r.nihai_karar, "Manuel İnceleme")

    def test_yuksek_borc_yuku_otomatik_onayi_engeller(self):
        kw = dict(gecikme_sayisi=0, en_uzun_gecikme=0, gecikmis_borc_tl=0, aylik_gelir_tl=40000)
        self.assertEqual(_bul("Onayla", mevcut_aylik_taksit_tl=25000, **kw).nihai_karar, "Manuel İnceleme")
        self.assertEqual(_bul("Onayla", mevcut_aylik_taksit_tl=20000, **kw).nihai_karar, "Onayla")
        self.assertEqual(_bul("Reddet", mevcut_aylik_taksit_tl=25000, **kw).nihai_karar, "Reddet")
        # unutulan borç yumuşatması borç yükünü aşamaz
        r = _bul("Manuel İnceleme", mevcut_aylik_taksit_tl=25000, aylik_gelir_tl=40000)
        self.assertEqual(r.nihai_karar, "Manuel İnceleme")

    def test_tam_odeyen_yuksek_kullanim_sadece_not(self):
        r = _bul("Manuel İnceleme", gecikme_sayisi=0, en_uzun_gecikme=0, gecikmis_borc_tl=0, limit_kullanim_orani=0.9, odeme_orani=1.0)
        self.assertEqual(r.nihai_karar, "Manuel İnceleme")
        self.assertEqual([d.kod for d in r.durumlar], ["yuksek_kullanim_tam_odeme"])


class KullaniciTest(unittest.TestCase):
    def setUp(self):
        self.db = os.path.join(tempfile.mkdtemp(), "t.db")

    def test_kayit_giris_ve_gecmis(self):
        kullanici.kayit_ol("Meryem", "parola123", self.db)
        self.assertTrue(kullanici.giris_yap("meryem", "parola123", self.db))
        self.assertFalse(kullanici.giris_yap("meryem", "yanlis-parola", self.db))
        self.assertFalse(kullanici.giris_yap("yok", "parola123", self.db))
        kullanici.gecmise_ekle("meryem", 0.31, "Reddet", "Manuel İnceleme", {"ozel_durum": ["x"]}, self.db)
        g = kullanici.gecmis("meryem", self.db)
        self.assertEqual(len(g), 1)
        self.assertEqual(g[0]["nihai_karar"], "Manuel İnceleme")
        self.assertEqual(kullanici.gecmis("baskasi", self.db), [])

    def test_kisitlar(self):
        with self.assertRaises(kullanici.KullaniciHatasi):
            kullanici.kayit_ol("ab", "parola123", self.db)
        with self.assertRaises(kullanici.KullaniciHatasi):
            kullanici.kayit_ol("meryem", "kisa", self.db)
        kullanici.kayit_ol("meryem", "parola123", self.db)
        with self.assertRaises(kullanici.KullaniciHatasi):
            kullanici.kayit_ol("MERYEM", "parola123", self.db)

    def test_bes_yanlis_denemede_kilitlenir(self):
        kullanici.kayit_ol("meryem", "parola123", self.db)
        for _ in range(kullanici.AZAMI_DENEME):
            self.assertFalse(kullanici.giris_yap("meryem", "yanlis123", self.db))
        with self.assertRaises(kullanici.KullaniciHatasi):
            kullanici.giris_yap("meryem", "parola123", self.db)
        with mock.patch("kullanici.time.time", return_value=time.time() + kullanici.KILIT_SANIYE + 1):
            self.assertTrue(kullanici.giris_yap("meryem", "parola123", self.db))

    def test_parola_harf_ve_rakam_ister(self):
        for zayif in ("abcdefgh", "12345678"):
            with self.assertRaises(kullanici.KullaniciHatasi):
                kullanici.kayit_ol("meryem", zayif, self.db)

    def test_parola_degistirme_ve_hesap_silme(self):
        kullanici.kayit_ol("meryem", "parola123", self.db)
        with self.assertRaises(kullanici.KullaniciHatasi):
            kullanici.parola_degistir("meryem", "yanlis123", "yeniparola1", self.db)
        kullanici.parola_degistir("meryem", "parola123", "yeniparola1", self.db)
        self.assertFalse(kullanici.giris_yap("meryem", "parola123", self.db))
        kullanici.gecmise_ekle("meryem", 0.1, "Onayla", "Onayla", {}, self.db)
        kullanici.hesabi_sil("meryem", "yeniparola1", self.db)
        self.assertFalse(kullanici.giris_yap("meryem", "yeniparola1", self.db))
        self.assertEqual(kullanici.gecmis("meryem", self.db), [])

    def test_parola_duz_saklanmaz(self):
        kullanici.kayit_ol("meryem", "parola123", self.db)
        with open(self.db, "rb") as f:
            self.assertNotIn(b"parola123", f.read())


@unittest.skipIf(AppTest is None, "streamlit kurulu değil")
class AkisTest(unittest.TestCase):
    def test_unutulan_borc_ornegi_ozel_durum_gosterir(self):
        at = AppTest.from_file(APP, default_timeout=180).run()
        at.button(key="ornek_unutulan").click().run()
        at.button(key="karar_ver").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        metin = " ".join(m.value for m in at.markdown)
        self.assertIn("Unutulan küçük borç", metin)
        self.assertTrue(any("**Manuel İnceleme** idi" in i.value for i in at.info))  # kural gerçekten karar değiştirmeli
        self.assertIn("Karar önerisi: Onayla", metin)  # Türkiye modunda model Manuel İnceleme der, kural bir kademe yumuşatır

    def test_karar_ver_butonu_ve_shap_aciklamasi(self):
        at = AppTest.from_file(APP, default_timeout=180).run()
        self.assertEqual(at.button(key="karar_ver").label, "⚖️ Karar Ver")
        at.button(key="karar_ver").click().run()
        self.assertTrue(any("SHAP ve LIME nedir" in e.label for e in at.expander))


if __name__ == "__main__":
    unittest.main()
