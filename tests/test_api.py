import os
import sys

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from api.main import app  # noqa: E402

istemci = TestClient(app)
ORNEK = {"kart_limiti": 50000, "ort_borc": 15000, "ort_odeme": 5000, "yas": 30, "aylik_gelir": 40000}


def test_saglik():
    assert istemci.get("/saglik").json() == {"durum": "calisiyor"}


def test_tahmin_arayuzle_ayni_sonucu_verir():
    v = istemci.post("/tahmin", json=ORNEK).json()
    assert round(v["risk"] * 100, 1) == 1.6  # arayüzde varsayılan başvurunun gösterdiği değer
    assert v["karar"] == "Onayla"
    assert len(v["katkilar"]) == 6


def test_unutulan_kucuk_borc_kurali_api_de_de_calisir():
    v = istemci.post("/tahmin", json=dict(ORNEK, ort_borc=25000, ort_odeme=20000, gecikme_sayisi=1,
                                          en_uzun_gecikme=2, son_ay_gecikme=2, gecikmis_borc=150)).json()
    assert v["model_karari"] == "Manuel İnceleme" and v["karar"] == "Onayla"


def test_tutarsiz_girdi_reddedilir():
    assert istemci.post("/tahmin", json=dict(ORNEK, en_uzun_gecikme=3)).status_code == 422
    assert istemci.post("/tahmin", json=dict(ORNEK, yas=10)).status_code == 422


def test_anahtar_tanimliysa_istenir(monkeypatch):
    monkeypatch.setenv("API_ANAHTARI", "deneme")
    assert istemci.post("/tahmin", json=ORNEK).status_code == 401
    assert istemci.post("/tahmin", json=ORNEK, headers={"X-API-Key": "deneme"}).status_code == 200
