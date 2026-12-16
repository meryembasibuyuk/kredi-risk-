import os
import sys
import unittest

import joblib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from decision_support import MODEL_YOLU, meta_yukle  # noqa: E402
from features import kullanici_ozellikleri  # noqa: E402
from metin import aciklama_metni  # noqa: E402
from oneri import hedef_bolge_esigi, onay_yollari  # noqa: E402
import pandas as pd  # noqa: E402

MODEL = joblib.load(MODEL_YOLU)
META = meta_yukle()
# Orta riskli (Manuel İnceleme) örnek: yüksek kullanım, düşük ödeme, 2 ay gecikme
GIRDI = kullanici_ozellikleri(120000, 95000, 9000, 2, 1, 1, 32)


class OneriTest(unittest.TestCase):
    def test_zaten_uygunsa_yol_yok(self):
        iyi = kullanici_ozellikleri(50000, 1000, 1000, 0, 0, 0, 40)
        self.assertEqual(onay_yollari(MODEL, iyi, META["esik_onay"], 50000, 1000), [])

    def test_yollar_hedefe_ulasir_ve_yon_dogru(self):
        l0, o0 = GIRDI["limit_kullanim_orani"].iloc[0], GIRDI["odeme_orani"].iloc[0]
        yollar = onay_yollari(MODEL, GIRDI, META["esik_onay"], 120000, 95000)
        for y in yollar:
            self.assertLess(y.yeni_risk, META["esik_onay"])
            self.assertLessEqual(y.yeni_limit_orani, l0 + 1e-9)   # kullanım artmaz
            self.assertGreaterEqual(y.yeni_odeme_orani, o0 - 1e-9)  # ödeme oranı azalmaz
            self.assertGreaterEqual(y.borc_azaltma_tl, 0)
            self.assertGreaterEqual(y.ek_odeme_tl, 0)

    def test_yeni_risk_modelle_tutarli(self):
        for y in onay_yollari(MODEL, GIRDI, META["esik_onay"], 120000, 95000):
            yeni = GIRDI.assign(limit_kullanim_orani=y.yeni_limit_orani, odeme_orani=y.yeni_odeme_orani)
            self.assertAlmostEqual(float(MODEL.predict_proba(yeni)[0, 1]), y.yeni_risk, places=6)

    def test_hedef_bolge(self):
        self.assertEqual(hedef_bolge_esigi("Reddet", 0.21, 0.5), ("Manuel İnceleme", 0.5))
        self.assertEqual(hedef_bolge_esigi("Manuel İnceleme", 0.21, 0.5), ("Onayla", 0.21))
        self.assertIsNone(hedef_bolge_esigi("Onayla", 0.21, 0.5))

    def test_ozet_metni_turkce_ve_buyuk_harfle_baslar(self):
        for y in onay_yollari(MODEL, GIRDI, META["esik_onay"], 120000, 95000):
            self.assertTrue(y.ozet()[0].isupper())
            self.assertIn("TL", y.ozet())

    def test_duzeltme_fonksiyonu_kullanilir(self):
        # Olasılıklar her durumda 0.01'e çekilirse hedef zaten sağlanmış sayılır
        self.assertEqual(onay_yollari(MODEL, GIRDI, META["esik_onay"], 120000, 95000, duzelt=lambda p: 0.01), [])


class MetinTest(unittest.TestCase):
    def test_artiran_ve_azaltan(self):
        etki = pd.Series({"limit_kullanim_orani": .06, "odeme_orani": .04, "gecikme_sayisi": .0,
                          "en_uzun_gecikme": .0, "son_ay_gecikme": -.02, "AGE": .0})
        m = aciklama_metni(etki, GIRDI)
        self.assertIn("en çok artıran", m)
        self.assertIn("en çok azaltan", m)
        self.assertIn("kart limit kullanımınız", m)

    def test_etkisizse_bilgi_mesaji(self):
        etki = pd.Series({c: 0.0 for c in GIRDI.columns})
        self.assertIn("belirgin", aciklama_metni(etki, GIRDI))


if __name__ == "__main__":
    unittest.main()
