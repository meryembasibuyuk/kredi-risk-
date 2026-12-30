"""Risk modelini dış uygulamalara (ör. mobil uygulama) açan REST API.

Çalıştırma (proje kökünden):
    pip install -r requirements-api.txt
    uvicorn api.main:app --reload
Etkileşimli doküman: http://127.0.0.1:8000/docs

API_ANAHTARI ortam değişkeni tanımlanırsa /tahmin isteği aynı değeri X-API-Key başlığında ister.
Akademik prototiptir; istek sınırlaması yoktur, internete bu hâliyle açılmamalıdır.
"""
from __future__ import annotations

import os
import secrets
import sys
from functools import lru_cache

import joblib
import numpy as np
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field, model_validator

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(KOK, "src"))

import analiz  # noqa: E402
import bank_matching  # noqa: E402
import ozel_durumlar  # noqa: E402
import xai  # noqa: E402
from decision_support import (EGITIM_TEMERRUT_ORANI, MODEL_YOLU, OOF_YOLU, bddk_takip_tablosu,  # noqa: E402
                              hedef_orana_gore_esik, karar_ver, meta_yukle, taban_orani_duzelt)
from features import kullanici_ozellikleri, oransal_ozellikler  # noqa: E402
from hizlandir import tek_is_parcacigi  # noqa: E402

app = FastAPI(title="Açıklanabilir Kredi Riski API", version="1.0",
              description="Akademik karar destek prototipi; gerçek bir banka kararı üretmez.")


class Basvuru(BaseModel):
    kart_limiti: float = Field(ge=1000, description="Toplam kart limiti (TL)")
    ort_borc: float = Field(ge=0, description="Son 6 ayda ortalama ekstre borcu (TL)")
    ort_odeme: float = Field(ge=0, description="Son 6 ayda ortalama ödeme (TL)")
    yas: int = Field(ge=18, le=79)
    gecikme_sayisi: int = Field(0, ge=0, le=6)
    en_uzun_gecikme: int = Field(0, ge=0, le=8)
    son_ay_gecikme: int = Field(0, ge=0, le=8)
    gecikmis_borc: float = Field(0, ge=0)
    aylik_gelir: float = Field(0, ge=0)
    mevcut_taksit: float = Field(0, ge=0)
    istenen_tutar: float = Field(0, ge=0, description="İstenen kredi tutarı (TL); 0 ise gelir kuralı uygulanmaz")
    vade: int = Field(24, ge=3, le=36)

    @model_validator(mode="after")
    def gecikme_tutarli(self):
        if self.son_ay_gecikme > self.en_uzun_gecikme:
            raise ValueError("son_ay_gecikme, en_uzun_gecikme değerinden büyük olamaz")
        if self.gecikme_sayisi == 0 and self.en_uzun_gecikme > 0:
            raise ValueError("gecikme_sayisi 0 iken gecikme süresi 0 olmalıdır")
        if self.gecikme_sayisi > 0 and self.en_uzun_gecikme == 0:
            raise ValueError("gecikme varsa en_uzun_gecikme en az 1 olmalıdır")
        if self.gecikme_sayisi == 6 and self.son_ay_gecikme == 0:
            raise ValueError("6 ayın 6'sında gecikme varsa son ayda da gecikme vardır")
        return self


class Sonuc(BaseModel):
    risk: float = Field(description="Temerrüt olasılığı (0-1), Türkiye kredi kartı takip oranına uyarlanmış")
    karar: str
    model_karari: str
    ozel_durumlar: list[str]
    katkilar: dict[str, float] = Field(description="SHAP: her özelliğin olasılığa katkısı")


@lru_cache(maxsize=1)
def kaynaklar():
    """Model, eşikler ve SHAP referans verisi bir kez yüklenir."""
    bddk = bddk_takip_tablosu().set_index("urun")["takip_orani_yuzde"]
    hedef = float(bddk["kredi_karti"]) / 100
    oof = np.load(OOF_YOLU)
    esikler = hedef_orana_gore_esik(oof["y"], oof["p"], hedef), meta_yukle()["esik_red"]
    return tek_is_parcacigi(joblib.load(MODEL_YOLU)), oransal_ozellikler(analiz.test_verisi()), hedef, esikler


def anahtar_denetle(x_api_key: str = Header("")) -> None:
    beklenen = os.environ.get("API_ANAHTARI")
    if beklenen and not secrets.compare_digest(x_api_key.encode(), beklenen.encode()):
        raise HTTPException(status_code=401, detail="Geçersiz ya da eksik API anahtarı")


@app.get("/saglik")
def saglik() -> dict:
    return {"durum": "calisiyor"}


@app.post("/tahmin", response_model=Sonuc, dependencies=[Depends(anahtar_denetle)])
def tahmin(b: Basvuru) -> Sonuc:
    model, referans, hedef, (esik_onay, esik_red) = kaynaklar()

    def uyarla(p):
        return taban_orani_duzelt(p, EGITIM_TEMERRUT_ORANI, hedef)

    girdi = kullanici_ozellikleri(b.kart_limiti, b.ort_borc, b.ort_odeme, b.gecikme_sayisi,
                                  b.en_uzun_gecikme, b.son_ay_gecikme, b.yas)
    risk = uyarla(float(model.predict_proba(girdi)[0, 1]))
    ozel = ozel_durumlar.durumlari_bul(
        karar=karar_ver(risk, esik_onay, esik_red), gecikme_sayisi=b.gecikme_sayisi,
        en_uzun_gecikme=b.en_uzun_gecikme, odeme_orani=float(girdi["odeme_orani"].iloc[0]),
        limit_kullanim_orani=float(girdi["limit_kullanim_orani"].iloc[0]), kart_limiti=b.kart_limiti,
        gecikmis_borc_tl=b.gecikmis_borc, mevcut_aylik_taksit_tl=b.mevcut_taksit, aylik_gelir_tl=b.aylik_gelir,
        istenen_taksit_tl=bank_matching.tahmini_taksit(b.istenen_tutar, b.vade) if b.istenen_tutar else 0.0)
    etki = xai.shap_etkileri(model, girdi, referans, uyarla)
    return Sonuc(risk=round(risk, 4), karar=ozel.nihai_karar, model_karari=ozel.model_karari,
                 ozel_durumlar=[d.ad for d in ozel.durumlar],
                 katkilar={k: round(float(v), 4) for k, v in etki.items()})
