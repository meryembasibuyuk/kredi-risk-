import os
import sys
import unittest

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(KOK, "src"))
import joblib  # noqa: E402
import koc  # noqa: E402
from decision_support import MODEL_YOLU  # noqa: E402
from features import kullanici_ozellikleri  # noqa: E402


class KocTest(unittest.TestCase):
    def test_gorevler_riski_dusurur(self):
        model = joblib.load(MODEL_YOLU)
        girdi = kullanici_ozellikleri(40000, 48000, 500, 6, 3, 3, 26)
        g = koc.gorevler(model, girdi, 40000)
        self.assertTrue(1 <= len(g) <= 3)
        self.assertTrue(all(x.dusus_puan > 0 for x in g))
        hepsi = {}
        for x in g:
            hepsi.update(x.degisiklik)
        fark = koc.risk_hesapla(model, girdi, {}) - koc.risk_hesapla(model, girdi, hepsi)
        self.assertAlmostEqual(fark * 100, sum(x.dusus_puan for x in g), places=6)


if __name__ == "__main__":
    unittest.main()
