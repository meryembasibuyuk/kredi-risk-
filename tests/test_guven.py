import os
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from features import OZELLIK_SIRASI, kullanici_ozellikleri  # noqa: E402
from guven import (GuvenKatmani, guvenli_karar, guven_seviyesi_belirle, kantil, wilson_araligi)  # noqa: E402
from decision_support import HAM_VERI_YOLU, OOF_YOLU  # noqa: E402


def _sentetik(n=20000, seed=0):
    """Kalibre bir modeli taklit eder: y ~ Bernoulli(p)."""
    rng = np.random.default_rng(seed)
    p = rng.beta(1.2, 4, n)
    y = (rng.random(n) < p).astype(int)
    X = pd.DataFrame({
        "limit_kullanim_orani": rng.uniform(0, 1.5, n), "odeme_orani": rng.uniform(0, 1, n),
        "gecikme_sayisi": rng.integers(0, 7, n), "en_uzun_gecikme": rng.integers(0, 5, n),
        "son_ay_gecikme": rng.integers(0, 4, n), "AGE": rng.integers(21, 70, n),
    })[OZELLIK_SIRASI]
    return p, y, X


class SaflikTest(unittest.TestCase):
    def test_kantil_sonlu_ornek_duzeltmesi(self):
        s = np.arange(1, 100)  # 99 skor
        self.assertEqual(kantil(s, 0.10), 90)       # ceil(100 * 0.9) = 90. en küçük
        self.assertEqual(kantil(s, 0.50), 50)
        self.assertEqual(kantil([1.0, 2.0], 0.01), float("inf"))  # örnek yetersiz

    def test_wilson(self):
        a, u = wilson_araligi(50, 100)
        self.assertTrue(0.40 < a < 0.5 < u < 0.60)
        self.assertEqual(wilson_araligi(0, 0), (0.0, 1.0))
        a0, u0 = wilson_araligi(0, 50)
        self.assertEqual(a0, 0.0)
        self.assertGreater(u0, 0.0)

    def test_guven_seviyesi_kurallari(self):
        self.assertEqual(guven_seviyesi_belirle((0,), "Uygun"), "Yüksek")
        self.assertEqual(guven_seviyesi_belirle((1,), "Uygun"), "Yüksek")
        self.assertEqual(guven_seviyesi_belirle((0,), "Sınırda"), "Orta")
        self.assertEqual(guven_seviyesi_belirle((0, 1), "Uygun"), "Orta")
        self.assertEqual(guven_seviyesi_belirle((0, 1), "Sınırda"), "Düşük")
        self.assertEqual(guven_seviyesi_belirle((0,), "Dışında"), "Düşük")
        self.assertEqual(guven_seviyesi_belirle((), "Uygun"), "Düşük")

    def test_guvenli_karar(self):
        self.assertEqual(guvenli_karar("Onayla", "Düşük")[0], "Manuel İnceleme")
        self.assertEqual(guvenli_karar("Reddet", "Düşük")[0], "Manuel İnceleme")
        self.assertEqual(guvenli_karar("Onayla", "Yüksek"), ("Onayla", None))
        self.assertEqual(guvenli_karar("Manuel İnceleme", "Düşük"), ("Manuel İnceleme", None))


class SentetikKatmanTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p, y, X = _sentetik(seed=1)
        cls.gk = GuvenKatmani(p, y, X)
        cls.p_test, cls.y_test, cls.X_test = _sentetik(seed=2)

    def test_sinif_kosullu_kapsama(self):
        for alfa in (0.05, 0.10, 0.20):
            in0, in1 = self.gk.kume_maskeleri(self.p_test, alfa)
            c0 = in0[self.y_test == 0].mean()
            c1 = in1[self.y_test == 1].mean()
            self.assertAlmostEqual(c0, 1 - alfa, delta=0.03, msg=f"sınıf 0, alfa={alfa}")
            self.assertAlmostEqual(c1, 1 - alfa, delta=0.03, msg=f"sınıf 1, alfa={alfa}")

    def test_kume_alfa_ile_buyur(self):
        boyut = lambda a: sum(map(np.sum, self.gk.kume_maskeleri(self.p_test, a)))
        self.assertGreater(boyut(0.05), boyut(0.20))

    def test_kapsam_dis_deger(self):
        x = self.X_test.iloc[[0]].copy()
        x["AGE"] = 18
        s = self.gk.degerlendir(x, 0.1)
        self.assertEqual(s.kapsam, "Dışında")
        self.assertEqual(s.guven_seviyesi, "Düşük")
        self.assertTrue(any("Yaş" in n for n in s.kapsam_notlari))

    def test_tipik_profil_uygun(self):
        kc = self.gk.kapsam_kontrolu(self.X_test.iloc[:2000])
        self.assertGreater((kc["kapsam"] == "Uygun").mean(), 0.9)

    def test_benzer_aralik_ve_hedef_oran(self):
        s1 = self.gk.degerlendir(self.X_test.iloc[[0]], 0.3)
        self.assertLessEqual(s1.aralik_alt, s1.gozlenen_oran)
        self.assertLessEqual(s1.gozlenen_oran, s1.aralik_ust)
        self.assertAlmostEqual(s1.gozlenen_oran, 0.3, delta=0.04)  # kalibre veri
        s2 = self.gk.degerlendir(self.X_test.iloc[[0]], 0.3, hedef_oran=0.057)
        self.assertLess(s2.gozlenen_oran, s1.gozlenen_oran)

    def test_toplu(self):
        t = self.gk.toplu(self.X_test.iloc[:50], self.p_test[:50])
        self.assertEqual(len(t), 50)
        self.assertTrue(set(t["guven"]) <= {"Yüksek", "Orta", "Düşük"})

    def test_uzunluk_hatasi(self):
        p, y, X = _sentetik(100)
        with self.assertRaises(ValueError):
            GuvenKatmani(p[:50], y, X)


@unittest.skipUnless(os.path.exists(HAM_VERI_YOLU) and os.path.exists(OOF_YOLU), "ham veri / OOF dosyası yok")
class GercekVeriTest(unittest.TestCase):
    def test_egitimden_kur_ve_18_yas(self):
        gk = GuvenKatmani.egitimden_kur()
        x = kullanici_ozellikleri(30000, 5000, 5000, 0, 0, 0, 18)
        s = gk.degerlendir(x, 0.12)
        self.assertEqual(s.kapsam, "Dışında")
        x2 = kullanici_ozellikleri(30000, 5000, 5000, 0, 0, 0, 35)
        self.assertEqual(gk.degerlendir(x2, 0.09).kapsam, "Uygun")
        q0, q1 = gk.esikler(0.10)
        self.assertTrue(0 < q0 < 1 and 0 < q1 < 1)


try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

_KART_BETIGI = """
import os, sys
sys.path.insert(0, os.path.join(r'{src}'))
from features import kullanici_ozellikleri
from guven_arayuz import guven_karti
x = kullanici_ozellikleri(30000, 5000, 5000, 0, 0, 0, 18)
guven_karti(x, 0.12, hedef_oran=0.057)
"""


@unittest.skipIf(AppTest is None or not os.path.exists(OOF_YOLU), "streamlit veya OOF dosyası yok")
class ArayuzTest(unittest.TestCase):
    def test_guven_karti_cizilir(self):
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
        at = AppTest.from_string(_KART_BETIGI.format(src=src), default_timeout=120).run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        self.assertTrue(any("Yaş" in w.value for w in at.warning))
        self.assertEqual(len(at.metric), 3)


if __name__ == "__main__":
    unittest.main()
