import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import hata_analizi as ha  # noqa: E402


def test_tablolar_elle_hesapla_ayni():
    y, p, g = [0, 0, 1, 1], [0.1, 0.9, 0.1, 0.9], [0, 1, 0, 1]
    assert ha.karisiklik(y, p, 0.2).to_numpy().tolist() == [[1, 1], [1, 1]]
    t = ha.grup_tablosu(y, p, g, 0.2).set_index("Grup")
    assert t.loc["Gecikmesi olmayan", "Yakalanan temerrüt"] == 0
    assert t.loc["Gecikmesi olan", "Yanlış alarm"] == 1
