import os
import sys
import unittest

import numpy as np
import pandas as pd

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(KOK, "src"))
from dis_dogrulama import (ORTAK, ece_hesapla, gmsc_hazirla, metrikler,  # noqa: E402
                           shap_tutarliligi, uci_ortak_ozellikler)


def ornek_gmsc() -> pd.DataFrame:
    """Yalnızca şema denemesi için küçük, uydurma GMSC benzeri tablo (gerçek veri değildir)."""
    return pd.DataFrame({
        "SeriousDlqin2yrs": [0, 1, 0, 1, 0, 0],
        "RevolvingUtilizationOfUnsecuredLines": [0.1, 5.0, 0.5, 0.9, 0.3, 0.2],
        "age": [40, 30, 55, 0, 28, 33],
        "NumberOfTime30-59DaysPastDueNotWorse": [0, 1, 0, 0, 98, 0],
        "NumberOfTime60-89DaysPastDueNotWorse": [0, 0, 2, 0, 98, 0],
        "NumberOfTimes90DaysLate": [0, 3, 0, 0, 98, 9],
    })


class GmscEslemeTest(unittest.TestCase):
    def test_temizlik_ve_eslemeler(self):
        X, y, notlar = gmsc_hazirla(ornek_gmsc())
        self.assertEqual(notlar["yer_tutucu_96_98_cikarilan"], 1)
        self.assertEqual(notlar["yas_18_alti_cikarilan"], 1)
        self.assertEqual(len(X), 4)
        self.assertEqual(list(X.columns), ORTAK)
        self.assertLessEqual(X["limit_kullanim_orani"].max(), 2)
        self.assertEqual(X["gecikme_sayisi"].max(), 6)
        self.assertEqual(list(X["en_uzun_gecikme"]), [0, 3, 2, 3])
        self.assertEqual(len(y), len(X))

    def test_hedefsiz_dosya_reddedilir(self):
        df = ornek_gmsc()
        df["SeriousDlqin2yrs"] = np.nan
        with self.assertRaises(ValueError):
            gmsc_hazirla(df)

    def test_eksik_sutun_reddedilir(self):
        with self.assertRaises(ValueError):
            gmsc_hazirla(ornek_gmsc().drop(columns=["age"]))


class UciEslemeTest(unittest.TestCase):
    def test_en_uzun_gecikme_3e_sinirlanir(self):
        satir = {"LIMIT_BAL": 1000, "AGE": 30, **{f"BILL_AMT{i}": 500 for i in range(1, 7)},
                 **{f"PAY_AMT{i}": 100 for i in range(1, 7)},
                 "PAY_0": 8, "PAY_2": 0, "PAY_3": 0, "PAY_4": 0, "PAY_5": 0, "PAY_6": 0}
        X = uci_ortak_ozellikler(pd.DataFrame([satir]))
        self.assertEqual(list(X.columns), ORTAK)
        self.assertEqual(X["en_uzun_gecikme"].iloc[0], 3)


class MetrikTest(unittest.TestCase):
    def test_ece_mukemmel_kalibrasyonda_sifira_yakin(self):
        rng = np.random.default_rng(0)
        p = rng.uniform(0, 1, 20000)
        y = (rng.uniform(0, 1, 20000) < p).astype(int)
        self.assertLess(ece_hesapla(y, p), 0.02)

    def test_metrikler_alanlari(self):
        rng = np.random.default_rng(1)
        y = rng.integers(0, 2, 500)
        p = np.clip(y * 0.3 + rng.uniform(0, 0.7, 500), 0, 1)
        m = metrikler(y, p, boot=20)
        self.assertGreater(m["roc_auc"], 0.5)
        self.assertLess(m["roc_auc_ga"][0], m["roc_auc_ga"][1])

    def test_shap_tutarliligi_ayni_siralama(self):
        s = {"pay_yuzde": {"limit_kullanim_orani": 20, "gecikme_sayisi": 40, "en_uzun_gecikme": 30, "AGE": 10},
             "yon_spearman": {"limit_kullanim_orani": 0.5, "gecikme_sayisi": 0.9, "en_uzun_gecikme": 0.8, "AGE": -0.2}}
        u = shap_tutarliligi(s, s)
        self.assertEqual(u["kendall_tau"], 1.0)
        self.assertTrue(u["ayni_en_onemli_ozellik"])
        self.assertTrue(all(u["yon_uyumu"].values()))


if __name__ == "__main__":
    unittest.main()
