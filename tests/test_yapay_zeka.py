import io
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import yapay_zeka as yz  # noqa: E402

B = {"risk": 12.0, "karar": "Onayla", "nedenler": "Neden.", "ozel_durumlar": [], "gorevler": []}


def _yanit(metin):
    return io.BytesIO(json.dumps({"candidates": [{"content": {"parts": [{"text": metin}]}}]}).encode())


class YapayZekaTest(unittest.TestCase):
    def test_ekstre_yalnizca_makul_sayilar(self):
        cevap = '{"kart_limiti": 40000, "donem_borcu": "çok", "odenen_tutar": -5, "ad": "x"}'
        with mock.patch("urllib.request.urlopen", return_value=_yanit(cevap)):
            self.assertEqual(yz.ekstre_oku(b"x", "image/png", "k"), ({"toplam_kart_limiti_tl": 40000}, None))
        with mock.patch("urllib.request.urlopen", return_value=_yanit("olmadı")):
            self.assertEqual(yz.ekstre_oku(b"x", "image/png", "k")[0], {})

    def test_karne_anahtarsiz_ve_hata_durumunda(self):
        self.assertIn("30 günlük plan", yz.karne(B)[0])
        with mock.patch("urllib.request.urlopen", side_effect=OSError):
            metin, yazdi, hata = yz.karne(B, "k")
        self.assertFalse(yazdi)
        self.assertEqual(hata, "OSError")


if __name__ == "__main__":
    unittest.main()


def test_sesi_yaziya_gercek_fonksiyon_calisir(monkeypatch):
    """Yalnızca ağ çağrısı taklit edilir; fonksiyonun kendisi çalışır."""
    monkeypatch.setattr(yz, "gemini_iste", lambda govde, anahtar, sure=20: ('"Asgari ödeme nedir?"', None))
    assert yz.sesi_yaziya(b"ses", "k") == ("Asgari ödeme nedir?", None)
