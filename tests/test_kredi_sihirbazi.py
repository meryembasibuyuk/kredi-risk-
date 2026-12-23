import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import bank_matching as bm  # noqa: E402


class KrediSihirbaziTest(unittest.TestCase):
    def test_taksit_siniri_ve_yasal_vade(self):
        t = bm.kredi_secenekleri(risk_olasiligi=0.05, karar="Onayla", yas=30, aylik_gelir=40000.0)
        self.assertTrue(len(t) > 0)
        self.assertTrue((t["Aylık taksit (TL)"] <= 20000).all())
        self.assertTrue((t.loc[t["Vade (ay)"] == 36, "En fazla tutar (TL)"] <= 125000).all())

    def test_reddet_veya_gelirsiz_secenek_yok(self):
        self.assertTrue(bm.kredi_secenekleri(risk_olasiligi=0.8, karar="Reddet", yas=30, aylik_gelir=40000.0).empty)
        self.assertTrue(bm.kredi_secenekleri(risk_olasiligi=0.05, karar="Onayla", yas=30, aylik_gelir=0.0).empty)


if __name__ == "__main__":
    unittest.main()
