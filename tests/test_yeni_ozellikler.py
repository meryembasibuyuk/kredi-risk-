import os
import sys
import unittest

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(KOK, "src"))
from features import kullanici_ozellikleri  # noqa: E402
from rapor import pdf_raporu  # noqa: E402
from senaryo import gecikmesiz_aylar  # noqa: E402


class YeniOzellikTest(unittest.TestCase):
    def test_gecikmeler_zamanla_pencereden_cikar(self):
        s = gecikmesiz_aylar(kullanici_ozellikleri(1000, 500, 100, 2, 1, 1, 30))
        self.assertEqual(list(s["gecikme_sayisi"]), [2, 2, 2, 2, 2, 1, 0])
        self.assertEqual(s["en_uzun_gecikme"].iloc[-1], 0)

    def test_pdf_uretilir(self):
        pdf = pdf_raporu(0.25, "Manuel İnceleme", "#E0A100", 0.2, 0.5, "Şğİı", ["Öneri"], [("Gelir", "1 TL")], [("Yaş", "30")])
        self.assertTrue(pdf.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
