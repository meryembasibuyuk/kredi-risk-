import io
import json
import os
import sys
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import asistan  # noqa: E402
import pandas as pd  # noqa: E402
import senaryo_sorusu  # noqa: E402

B = {"risk": 18.0, "karar": "Manuel İnceleme", "nedenler": "Gecikme riski artırıyor.", "ozel_durumlar": [], "gorevler": ["Zamanında ödeyin"]}


class AsistanTest(unittest.TestCase):
    def test_yerel_cevaplar(self):
        self.assertIn("Gecikme", asistan.cevapla("Neden böyle çıktı?", B)[0])
        self.assertIn("Zamanında", asistan.cevapla("NASIL düşürürüm", B)[0])
        self.assertIn("SHAP", asistan.cevapla("shap nedir", B)[0])

    def test_model_cevabi_ve_hata_durumunda_yedek(self):
        yanit = io.BytesIO(json.dumps({"candidates": [{"content": {"parts": [{"text": "Merhaba"}]}}]}).encode())
        with mock.patch("urllib.request.urlopen", return_value=yanit):
            self.assertEqual(asistan.cevapla("selam", B, "x"), ("Merhaba", True, None))
        with mock.patch("urllib.request.urlopen", side_effect=OSError):
            self.assertEqual(asistan.cevapla("neden", B, "x")[1:], (False, "OSError"))
        red = urllib.error.HTTPError("u", 400, "Bad Request", {}, io.BytesIO(b'{"error": {"status": "INVALID_ARGUMENT"}}'))
        with mock.patch("urllib.request.urlopen", side_effect=red):
            self.assertEqual(asistan.cevapla("neden", B, "x")[2], "HTTP 400 INVALID_ARGUMENT")

    def test_yogun_modelde_yedege_gecer(self):
        yogun = urllib.error.HTTPError("u", 503, "Unavailable", {}, io.BytesIO(b"{}"))
        yanit = io.BytesIO(json.dumps({"candidates": [{"content": {"parts": [{"text": "Tamam"}]}}]}).encode())
        with mock.patch("urllib.request.urlopen", side_effect=[yogun, TimeoutError(), yanit]) as cagri:
            self.assertEqual(asistan.cevapla("selam", B, "x"), ("Tamam", True, None))
        self.assertIn(asistan.MODELLER[2], cagri.call_args.args[0].full_url)

    def test_kredi_tutari_ve_sohbet_gecmisi(self):
        b = dict(B, kredi_secenekleri=[{"Vade (ay)": 12, "En fazla tutar (TL)": 125000}])
        self.assertIn("125.000 TL", asistan.cevapla("Ne kadar kredi alabilirim?", b)[0])
        yanit = io.BytesIO(json.dumps({"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}).encode())
        with mock.patch("urllib.request.urlopen", return_value=yanit) as cagri:
            asistan.cevapla("peki ya 24 ay?", b, "x", gecmis=[("soru", "cevap")])
        govde = json.loads(cagri.call_args.args[0].data)
        self.assertEqual([c["role"] for c in govde["contents"]], ["user", "model", "user"])

    def test_senaryo_yonu_ve_sayilar(self):
        g = pd.DataFrame([{"gecikme_sayisi": 2, "en_uzun_gecikme": 2, "son_ay_gecikme": 1,
                           "limit_kullanim_orani": 0.5, "odeme_orani": 0.3, "yas": 30}])
        c = lambda q: senaryo_sorusu.cozumle(q, g, 50000, 15000)
        self.assertEqual(c("3 ay gecikirsem ne olur?")[1]["gecikme_sayisi"], 5)
        self.assertEqual(c("zamanında ödemezsem ne olur?")[1]["son_ay_gecikme"], 1)
        self.assertEqual(c("6 ay zamanında ödersem?")[1]["gecikme_sayisi"], 0)
        self.assertAlmostEqual(c("8,5 bin ödersem?")[1]["odeme_orani"], 8500 / 15000)
        self.assertEqual(c("borcumun yarısını ödersem?")[1]["odeme_orani"], 0.5)
        self.assertEqual(c("borcumu 5000 azaltırsam?")[1]["limit_kullanim_orani"], 0.2)
        self.assertIsNone(c("100 bin TL borç alsam?"))


if __name__ == "__main__":
    unittest.main()
