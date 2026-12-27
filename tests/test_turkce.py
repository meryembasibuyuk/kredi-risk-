import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from turkce import yuzde  # noqa: E402


def test_yuzde_ekleri():
    assert yuzde(6) == "%6'sını"
    assert yuzde(91, "yonelme") == "%91'ine"
    assert yuzde(50) == "%50'sini"
    assert yuzde(30, "tamlayan") == "%30'unun"
    assert yuzde(40) == "%40'ını"
    assert yuzde(100) == "%100'ünü"
