import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import bank_matching  # noqa: E402
import oyun  # noqa: E402


def test_iki_siniftan_da_musteri_gelir():
    y = [0] * 90 + [1] * 10
    rng = np.random.default_rng(0)
    pay = np.mean([y[oyun.musteri_sec(y, rng)] for _ in range(400)])
    assert 0.4 < pay < 0.6


def test_odeme_plani_borcu_sifirlar():
    plan = bank_matching.odeme_plani(50000, 3.0, 24)
    assert len(plan) == 24
    assert plan["Kalan borç (TL)"].iloc[-1] == 0
    assert abs(plan["Anapara (TL)"].sum() - 50000) < 1
