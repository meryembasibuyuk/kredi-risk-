import os
import sys
import unittest

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import numpy as np  # noqa: E402
from decision_support import (EGITIM_TEMERRUT_ORANI, bddk_takip_orani, hedef_orana_gore_esik, karar_detayi_olustur, karar_ver,  # noqa: E402
                              taban_orani_duzelt)
from features import kullanici_ozellikleri  # noqa: E402
from xai import etken_ozeti  # noqa: E402


class TemelTest(unittest.TestCase):
    def test_karar_sinirlari(self):
        self.assertEqual(karar_ver(0.20, 0.21, 0.5), "Onayla")
        self.assertEqual(karar_ver(0.21, 0.21, 0.5), "Manuel İnceleme")
        self.assertEqual(karar_ver(0.50, 0.21, 0.5), "Reddet")

    def test_karar_gecersiz_girdiler(self):
        with self.assertRaises(ValueError):
            karar_ver(-0.1, 0.21, 0.5)
        with self.assertRaises(ValueError):
            karar_ver(1.2, 0.21, 0.5)
        with self.assertRaises(ValueError):
            karar_ver(0.3, 0.5, 0.21)

    def test_karar_detayi_gerekce(self):
        detay = karar_detayi_olustur(0.30, 0.21, 0.50, uyarlanmis_taban_orani=0.15)
        self.assertEqual(detay.karar, "Manuel İnceleme")
        self.assertEqual(detay.uyarlanmis_taban_orani, 0.15)
        self.assertIn("%30.0", detay.gerekce)

    def test_oranlar(self):
        x = kullanici_ozellikleri(1000, 500, 900, 0, 0, 0, 30).iloc[0]
        self.assertEqual(x["limit_kullanim_orani"], 0.5)
        self.assertEqual(x["odeme_orani"], 1.0)

    def test_taban_orani_duzeltme(self):
        # ayni oran -> degisim yok
        self.assertAlmostEqual(taban_orani_duzelt(0.3), 0.3)
        # hedef oran dusukse olasilik azalir, yuksekse artar
        self.assertLess(taban_orani_duzelt(0.3, hedef_oran=0.10), 0.3)
        self.assertGreater(taban_orani_duzelt(0.3, hedef_oran=0.40), 0.3)
        # hedef = kaynak oran, p = kaynak oran ise p = hedef oran cikmali
        self.assertAlmostEqual(taban_orani_duzelt(EGITIM_TEMERRUT_ORANI, hedef_oran=0.10), 0.10)
        # 0 ve 1 sinir degerleri korunur
        self.assertEqual(taban_orani_duzelt(0.0, hedef_oran=0.10), 0.0)
        self.assertEqual(taban_orani_duzelt(1.0, hedef_oran=0.10), 1.0)
        with self.assertRaises(ValueError):
            taban_orani_duzelt(0.3, hedef_oran=1.5)

    def test_xai_etken_ozeti(self):
        seri = pd.Series({
            "gecikme": 0.18,
            "limit_kullanim_orani": 0.09,
            "odeme_orani": -0.12,
            "yas": -0.04,
            "sabit": 0.0,
        })
        ozet = etken_ozeti(seri, top_n=2)
        self.assertEqual(ozet["riski_artiran"], ["gecikme (+0.180)", "limit_kullanim_orani (+0.090)"])
        self.assertEqual(ozet["riski_azaltan"], ["odeme_orani (-0.120)", "yas (-0.040)"])

    def test_bddk_takip_orani_okunur(self):
        self.assertAlmostEqual(bddk_takip_orani("kredi_karti"), 0.057)
        self.assertGreater(bddk_takip_orani("ihtiyac_kredisi"), bddk_takip_orani("sektor_ortalamasi"))
        with self.assertRaises(KeyError):
            bddk_takip_orani("olmayan_urun")

    def test_hedef_orana_gore_esik(self):
        rng = np.random.default_rng(0)
        p = rng.beta(1.2, 4, 20000)          # kaynak popülasyonda kalibre sayılan olasılıklar
        y = (rng.random(20000) < p).astype(int)
        kaynak = float(y.mean())
        # hedef = kaynak -> ağırlık ve kaydırma yok
        self.assertEqual(hedef_orana_gore_esik(y, p, None, kaynak), hedef_orana_gore_esik(y, p, kaynak, kaynak))
        e = hedef_orana_gore_esik(y, p, 0.05, kaynak)
        self.assertTrue(0.0 < e < 0.5)
        # maliyet oranı 5:1 ise kalibre olasılıkta teorik eşik 1/6'ya yakın olmalı
        self.assertAlmostEqual(hedef_orana_gore_esik(y, p, None, kaynak), 1 / 6, delta=0.03)

    def test_duyarlilik_tablosu_bolge_paylari_toplami(self):
        from duyarlilik import duyarlilik_tablosu
        rng = np.random.default_rng(1)
        p = rng.beta(1.2, 4, 5000)
        y = (rng.random(5000) < p).astype(int)
        t = duyarlilik_tablosu(y, p, y, p, 0.5, oranlar=(0.05, 0.10), kaynak=float(y.mean()))
        payi = t[["Onayla payı", "Manuel İnceleme payı", "Reddet payı"]].sum(axis=1)
        self.assertTrue(np.allclose(payi, 1.0))
        # hedef oran arttıkça Onayla payı azalır
        self.assertGreater(t["Onayla payı"].iloc[0], t["Onayla payı"].iloc[1])


if __name__ == "__main__":
    unittest.main()
