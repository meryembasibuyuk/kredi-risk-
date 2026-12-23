import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import gorsel  # noqa: E402


class GorselTest(unittest.TestCase):
    def test_siralama(self):
        self.assertEqual(gorsel.daha_riskli_orani(0.3, [0.1, 0.2, 0.4, 0.5]), 50)

    def test_yuz_nokta_ve_isaretli_sayisi(self):
        h = gorsel.yuz_kisi_html(0.18, "#abc")
        self.assertEqual(h.count("<i "), 100)
        self.assertEqual(h.count("background:#abc"), 18)
        self.assertIn("1'den azı", gorsel.yuz_kisi_html(0.001, "#abc"))


if __name__ == "__main__":
    unittest.main()
