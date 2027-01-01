"""E-posta doğrulamalı kayıt ve parola yenileme testleri (gerçek e-posta gönderilmez)."""
import os
import smtplib
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import eposta  # noqa: E402
import kullanici  # noqa: E402

try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", "app.py")


class DogrulamaTest(unittest.TestCase):
    def setUp(self):
        self.db = os.path.join(tempfile.mkdtemp(), "t.db")
        self.kodlar = []

    def gonder(self, alici, kod):
        self.kodlar.append(kod)

    def _sonra(self, saniye):
        return mock.patch("kullanici.time.time", return_value=time.time() + saniye)

    def _hesap_ac(self):
        kullanici.kayit_kodu_iste("Meryem", "parola123", "M@Ornek.com", self.gonder, self.db)
        return kullanici.kaydi_dogrula("m@ornek.com", self.kodlar[-1], self.db)

    def test_hesap_ancak_dogru_kodla_acilir(self):
        kullanici.kayit_kodu_iste("meryem", "parola123", "m@ornek.com", self.gonder, self.db)
        self.assertFalse(kullanici.giris_yap("meryem", "parola123", self.db))
        yanlis = "000000" if self.kodlar[0] != "000000" else "111111"
        with self.assertRaises(kullanici.KullaniciHatasi):
            kullanici.kaydi_dogrula("m@ornek.com", yanlis, self.db)
        self.assertEqual(kullanici.kaydi_dogrula("m@ornek.com", self.kodlar[0], self.db), "meryem")
        self.assertTrue(kullanici.giris_yap("meryem", "parola123", self.db))

    def test_suresi_dolan_ve_cok_denenen_kod_gecmez(self):
        kullanici.kayit_kodu_iste("meryem", "parola123", "m@ornek.com", self.gonder, self.db)
        with self._sonra(kullanici.KOD_SANIYE + 1), self.assertRaises(kullanici.KullaniciHatasi):
            kullanici.kaydi_dogrula("m@ornek.com", self.kodlar[0], self.db)
        yanlis = "000000" if self.kodlar[0] != "000000" else "111111"
        for _ in range(kullanici.AZAMI_DENEME):
            with self.assertRaises(kullanici.KullaniciHatasi):
                kullanici.kaydi_dogrula("m@ornek.com", yanlis, self.db)
        with self.assertRaises(kullanici.KullaniciHatasi):
            kullanici.kaydi_dogrula("m@ornek.com", self.kodlar[0], self.db)

    def test_gonderim_sinirlari_ve_gecersiz_adres(self):
        with self.assertRaises(kullanici.KullaniciHatasi):
            kullanici.kayit_kodu_iste("meryem", "parola123", "gecersiz", self.gonder, self.db)
        kullanici.kayit_kodu_iste("meryem", "parola123", "m@ornek.com", self.gonder, self.db)
        with self.assertRaises(kullanici.KullaniciHatasi):
            kullanici.kayit_kodu_iste("meryem", "parola123", "m@ornek.com", self.gonder, self.db)
        for i in range(1, kullanici.SAATLIK_ADRES):
            with self._sonra(i * 61):
                kullanici.kayit_kodu_iste("meryem", "parola123", "m@ornek.com", self.gonder, self.db)
        with self._sonra(600), self.assertRaises(kullanici.KullaniciHatasi):
            kullanici.kayit_kodu_iste("meryem", "parola123", "m@ornek.com", self.gonder, self.db)

    def test_parola_yenileme_ve_ayni_eposta(self):
        self.assertEqual(self._hesap_ac(), "meryem")
        with self.assertRaises(kullanici.KullaniciHatasi):
            kullanici.kayit_kodu_iste("baska", "parola123", "m@ornek.com", self.gonder, self.db)
        kullanici.sifirlama_kodu_iste("yok@ornek.com", self.gonder, self.db)
        self.assertEqual(len(self.kodlar), 1)  # kayıtlı olmayan adrese e-posta gitmez
        with self._sonra(61):
            kullanici.sifirlama_kodu_iste("m@ornek.com", self.gonder, self.db)
            self.assertEqual(kullanici.parola_sifirla("m@ornek.com", self.kodlar[-1], "yeniparola1", self.db), "meryem")
        self.assertTrue(kullanici.giris_yap("meryem", "yeniparola1", self.db))
        self.assertFalse(kullanici.giris_yap("meryem", "parola123", self.db))
        kullanici.hesabi_sil("meryem", "yeniparola1", self.db)
        self.assertTrue(kullanici.sifirlama_kodu_iste("m@ornek.com", self.gonder, self.db))
        self.assertEqual(len(self.kodlar), 2)  # silinen hesaba kod gitmez

    def test_eski_veritabani_guncellenir(self):
        import sqlite3
        con = sqlite3.connect(self.db)
        con.execute("CREATE TABLE kullanici (ad TEXT PRIMARY KEY, tuz BLOB NOT NULL, ozet BLOB NOT NULL, olusturma TEXT NOT NULL)")
        con.commit()
        con.close()
        self.assertEqual(self._hesap_ac(), "meryem")

    def test_gonderim_hatasi_anlasilir_mesaj_verir(self):
        with mock.patch("smtplib.SMTP_SSL", side_effect=smtplib.SMTPException("x")), self.assertRaises(eposta.EpostaHatasi):
            eposta.kod_gonder("m@ornek.com", "123456", "Deneme", "g@ornek.com", "s")


@unittest.skipIf(AppTest is None, "streamlit kurulu değil")
class ArayuzTest(unittest.TestCase):
    def test_uygulamada_kodla_kayit(self):
        db = os.path.join(tempfile.mkdtemp(), "t.db")
        at = AppTest.from_file(APP, default_timeout=180)
        at.secrets["EPOSTA_ADRES"], at.secrets["EPOSTA_SIFRE"] = "g@ornek.com", "abcd efgh"
        gonderilen = {}
        with mock.patch("eposta.kod_gonder", lambda alici, kod, *a: gonderilen.update(kod=kod)), \
                mock.patch.object(kullanici.kayit_kodu_iste, "__defaults__", (db,)), \
                mock.patch.object(kullanici.kaydi_dogrula, "__defaults__", (db,)), \
                mock.patch.object(kullanici.gecmis, "__defaults__", (db, 50)):
            at.run()
            alan = {t.label: t for t in at.text_input}
            alan["E-posta"].input("m@ornek.com")
            [t for t in at.text_input if t.label == "Kullanıcı adı"][-1].input("meryem")
            [t for t in at.text_input if t.label == "Parola"][-1].input("parola123")
            alan["Parola (tekrar)"].input("parola123")
            next(b for b in at.button if b.label == "Doğrulama kodu gönder").click().run()
            next(t for t in at.text_input if t.label == "Doğrulama kodu").input(gonderilen["kod"])
            next(b for b in at.button if b.label == "Doğrula ve hesabı aç").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        self.assertEqual(at.session_state["kullanici"], "meryem")


if __name__ == "__main__":
    unittest.main()
