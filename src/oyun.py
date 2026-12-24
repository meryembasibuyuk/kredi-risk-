"""'Modele karşı' oyunu: ziyaretçi ile model aynı test müşterisi için tahmin yapar."""
from __future__ import annotations

import numpy as np


def musteri_sec(y, rng: np.random.Generator) -> int:
    """Yarı yarıya ödeyen ve temerrüde düşen müşteri gelecek biçimde bir satır numarası seçer."""
    y = np.asarray(y)
    sinif = int(rng.integers(2))
    return int(rng.choice(np.flatnonzero(y == sinif)))


def model_tahmini(olasilik: float, taban_oran: float) -> int:
    """Sınıflar yarı yarıya seçildiği için eşik 0,5 değil, modelin eğitildiği taban orandır."""
    return int(olasilik >= taban_oran)
