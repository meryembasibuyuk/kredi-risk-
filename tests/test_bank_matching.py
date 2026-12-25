import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import bank_matching as bm  # noqa: E402


class BankMatchingTest(unittest.TestCase):
    def setUp(self):
        self.vt = bm.vade_kurallari_yukle()
        self.bankalar = bm.banka_yukle()

    def test_azami_vade_kademeleri(self):
        self.assertEqual(bm.azami_vade(50000, self.vt), 36)
        self.assertEqual(bm.azami_vade(125000, self.vt), 36)
        self.assertEqual(bm.azami_vade(125001, self.vt), 36)
        self.assertEqual(bm.azami_vade(250000, self.vt), 36)
        self.assertEqual(bm.azami_vade(250001, self.vt), 24)

    def test_taksit_bilinen_deger(self):
        # 12000 TL, %0 faiz, 12 ay -> 1000
        self.assertAlmostEqual(bm.taksit_hesapla(12000, 0, 12), 1000.0)
        # anüite: taksit * vade > anapara
        self.assertGreater(bm.taksit_hesapla(50000, 3.5, 24) * 24, 50000)
        with self.assertRaises(ValueError):
            bm.taksit_hesapla(-1000, 3.5, 12)
        with self.assertRaises(ValueError):
            bm.taksit_hesapla(10000, -1.0, 12)

    def test_azami_tutar_taksitle_tutarli(self):
        t = bm.azami_tutar(5000, 3.5, 24, self.vt)
        self.assertLessEqual(bm.taksit_hesapla(t, 3.5, 24), 5000 + 1e-6)
        # 36 ay istenirse tutar 250000'i geçemez (aksi halde vade 24'e düşer)
        self.assertLessEqual(bm.azami_tutar(100000, 3.5, 36, self.vt), 250000)

    def test_yas_ve_belge_uygunsuz(self):
        s = bm.degerlendir(0.1, "Onayla", 17, 30000, 50000, 24, bankalar=self.bankalar, vade_tablosu=self.vt)
        self.assertTrue(all(x.ihtimal == "Uygun değil" for x in s))
        s = bm.degerlendir(0.1, "Onayla", 30, 30000, 50000, 24, gelir_belgesi_var=False,
                           bankalar=self.bankalar, vade_tablosu=self.vt)
        self.assertTrue(all(x.ihtimal == "Uygun değil" for x in s))

    def test_karar_ihtimal_esleme(self):
        for karar, beklenen in [("Onayla", "Yüksek"), ("Manuel İnceleme", "Orta"), ("Reddet", "Düşük")]:
            s = bm.degerlendir(0.1, karar, 30, 100000, 20000, 12, bankalar=self.bankalar, vade_tablosu=self.vt)
            self.assertTrue(all(x.ihtimal == beklenen for x in s), karar)

    def test_tanimsiz_karar_guvenli_donus(self):
        s = bm.degerlendir(0.1, "Bilinmeyen", 30, 100000, 20000, 12, bankalar=self.bankalar, vade_tablosu=self.vt)
        self.assertTrue(all(x.ihtimal == "Orta" for x in s))

    def test_sifir_gelir_uc_durum(self):
        s = bm.degerlendir(0.05, "Onayla", 30, 0, 20000, 12, bankalar=self.bankalar, vade_tablosu=self.vt)
        self.assertTrue(all(x.ihtimal == "Düşük" for x in s))
        self.assertTrue(all(x.azami_tutar_tl == 0 for x in s))

    def test_yuksek_taksit_yuku_ihtimali_dusurur(self):
        s = bm.degerlendir(0.05, "Onayla", 30, 20000, 200000, 24, bankalar=self.bankalar, vade_tablosu=self.vt)
        self.assertTrue(all(x.ihtimal == "Düşük" for x in s))

    def test_vade_kisitlanir(self):
        s = bm.degerlendir(0.05, "Onayla", 30, 200000, 300000, 36, bankalar=self.bankalar, vade_tablosu=self.vt)
        self.assertTrue(all(x.uygulanan_vade_ay == 24 for x in s))

    def test_eksik_faiz_ortanca(self):
        eksik = self.bankalar.copy()
        eksik.loc[eksik["banka"] == "Garanti BBVA", "referans_faiz_yuzde"] = float("nan")
        s = {x.banka: x for x in bm.degerlendir(0.05, "Onayla", 30, 100000, 20000, 12,
                                               bankalar=eksik, vade_tablosu=self.vt)}
        self.assertAlmostEqual(s["Garanti BBVA"].faiz_yuzde, eksik["referans_faiz_yuzde"].dropna().median())

    def test_siralama(self):
        s = bm.degerlendir(0.05, "Onayla", 30, 100000, 20000, 12, bankalar=self.bankalar, vade_tablosu=self.vt)
        toplamlar = [x.toplam_geri_odeme_tl for x in s]
        self.assertEqual(toplamlar, sorted(toplamlar))

    def test_findeks_bandi(self):
        self.assertEqual(bm.findeks_bandi(900), "Kritik")
        self.assertEqual(bm.findeks_bandi(1800), "Prestijli")
        self.assertIsNone(bm.findeks_bandi(None))
        self.assertIsNone(bm.findeks_bandi(-5))


if __name__ == "__main__":
    unittest.main()
