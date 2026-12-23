import os
import sys
import unittest

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(KOK, "src"))
from features import kullanici_ozellikleri  # noqa: E402
from onay_plani import plan_girdileri  # noqa: E402


class OnayPlaniTest(unittest.TestCase):
    def test_borc_azalir_ve_gecikme_cikar(self):
        girdi = kullanici_ozellikleri(10000, 8000, 800, 2, 1, 0, 30)
        p = plan_girdileri(girdi, 10000, 8000, 2000, 500)
        self.assertAlmostEqual(p["limit_kullanim_orani"].iloc[0], 0.8)
        self.assertLess(p["limit_kullanim_orani"].iloc[-1], 0.1)
        self.assertEqual(p["gecikme_sayisi"].iloc[-1], 0)
        self.assertTrue(p["odeme_orani"].between(0, 1).all())


if __name__ == "__main__":
    unittest.main()
