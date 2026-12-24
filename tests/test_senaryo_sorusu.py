import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from features import kullanici_ozellikleri  # noqa: E402
from senaryo_sorusu import cozumle  # noqa: E402

G = kullanici_ozellikleri(50000, 15000, 5000, 2, 2, 2, 30)


class SenaryoSorusuTest(unittest.TestCase):
    def _c(self, soru):
        r = cozumle(soru, G, 50000, 15000)
        return r and r[1]

    def test_cozumleme(self):
        self.assertEqual(self._c("Her ay 7.500 TL ödersem ne olur?"), {"odeme_orani": 0.5})
        self.assertEqual(self._c("borcumu 10 bin TL'ye indirirsem"), {"limit_kullanim_orani": 0.2})
        self.assertEqual(self._c("ekstrenin %80'ini ödersem"), {"odeme_orani": 0.8})
        self.assertEqual(self._c("6 ay zamanında ödersem")["gecikme_sayisi"], 0)

    def test_senaryo_olmayan_sorular(self):
        for soru in ("Neden bu sonuç çıktı?", "24 ay için ne kadar?", "peki 24 ay için"):
            self.assertIsNone(self._c(soru))


if __name__ == "__main__":
    unittest.main()
