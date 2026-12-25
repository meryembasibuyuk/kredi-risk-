import datetime as dt
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import bank_matching as bm  # noqa: E402
import turkiye_kurallari as tk  # noqa: E402


def test_asgari_oran_dilimleri():
    assert [tk.asgari_oran(x) for x in (50_000, 100_000, 150_000, 200_000, 300_000)] == [0.2, 0.2, 0.3, 0.3, 0.4]


def test_faiz_dilimi_2027de_degisir():
    assert tk.azami_faiz(35_000, dt.date(2026, 12, 31)) == 3.58
    assert tk.azami_faiz(35_000, dt.date(2027, 1, 1)) == 3.08


def test_asgari_odemede_borc_azalir_ama_maliyet_dogar():
    t = tk.asgari_odeme_senaryosu(20_000, 50_000)
    assert t["Kalan borç (TL)"].iloc[-1] < 20_000
    assert t["Faiz ve vergi (TL)"].sum() > 0


def test_kredi_taksidi_vergili():
    s = bm.degerlendir(0.05, "Onayla", 30, 100_000, 50_000, 24)[0]
    assert s.taksit_tl > bm.taksit_hesapla(50_000, s.faiz_yuzde, 24)
    assert abs(s.taksit_tl - bm.taksit_hesapla(50_000, s.faiz_yuzde * 1.3, 24)) < 0.01
