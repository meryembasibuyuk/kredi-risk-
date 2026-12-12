"""Karar destek kuralları. Eşikler tek kaynaktan (models/model_metadata.json) okunur."""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
import os

EGITIM_TEMERRUT_ORANI = 0.2212  # UCI, 30.000 kayıt

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_KOK_DIZIN = KOK
MODEL_YOLU = os.path.join(KOK, "models", "kredi_risk_modeli_oransal.pkl")
HAM_VERI_YOLU = os.path.join(KOK, "data", "raw", "UCI_Credit_Card.csv")
META_YOLU = os.path.join(KOK, "models", "model_metadata.json")


BDDK_TAKIP_YOLU = os.path.join(KOK, "data", "external", "bddk_takip_oranlari.csv")
OOF_YOLU = os.path.join(KOK, "models", "oof_olasiliklari.npz")


def bddk_takip_orani(urun: str = "kredi_karti", yol: str = BDDK_TAKIP_YOLU) -> float:
    """BDDK takip oranını (0-1) döndürür. Türkiye senaryosunun hedef temerrüt oranı olarak kullanılır."""
    import pandas as pd

    tablo = pd.read_csv(yol, encoding="utf-8")
    satir = tablo[tablo["urun"] == urun]
    if satir.empty:
        raise KeyError(f"BDDK takip oranı bulunamadı: {urun}")
    return float(satir["takip_orani_yuzde"].iloc[0]) / 100.0


def bddk_takip_tablosu(yol: str = BDDK_TAKIP_YOLU):
    import pandas as pd

    return pd.read_csv(yol, encoding="utf-8")


def ham_veri_yolu() -> str:
    """Ham veri dosyasının yolu; yoksa nereden indirileceğini söyleyen anlaşılır bir hata verir."""
    if not os.path.exists(HAM_VERI_YOLU):
        raise FileNotFoundError(
            "Ham veri bulunamadı: data/raw/UCI_Credit_Card.csv. UCI deposundan indirip bu klasöre koyun "
            "(https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients). Ayrıntı: data/raw/README.md"
        )
    return HAM_VERI_YOLU


@dataclass
class KararDetayi:
    karar: str
    gerekce: str
    uyarlanmis_taban_orani: float | None = None


def meta_yukle(meta_yolu: str = META_YOLU) -> dict:
    """Model eşik ve meta bilgilerini yükler; dosya yoksa varsayılan eşikleri döner."""
    varsayilan = {"esik_onay": 0.25, "esik_red": 0.55}
    if not os.path.exists(meta_yolu):
        return varsayilan
    with open(meta_yolu, "r", encoding="utf-8") as f:
        veri = json.load(f)
    return {
        "esik_onay": float(veri.get("esik_onay", varsayilan["esik_onay"])),
        "esik_red": float(veri.get("esik_red", varsayilan["esik_red"])),
        **{k: v for k, v in veri.items() if k not in ("esik_onay", "esik_red")},
    }


def taban_orani_duzelt(
    olasilik: float,
    kaynak_oran: float = EGITIM_TEMERRUT_ORANI,
    hedef_oran: float | None = None,
) -> float:
    """Hedef popülasyon temerrüt oranına göre olasılığı log-odds kaydırmasıyla uyarlar."""
    p_ham = float(olasilik)
    if not (0.0 <= p_ham <= 1.0):
        raise ValueError("olasilik 0.0 ile 1.0 arasında olmalıdır.")

    p_src_ham = float(kaynak_oran)
    if not (0.0 < p_src_ham < 1.0):
        raise ValueError("kaynak_oran 0.0 ile 1.0 arasında olmalıdır.")

    if hedef_oran is None:
        return p_ham

    p_dst_ham = float(hedef_oran)
    if not (0.0 < p_dst_ham < 1.0):
        raise ValueError("hedef_oran 0.0 ile 1.0 arasında olmalıdır.")

    if p_ham == 0.0:
        return 0.0
    if p_ham == 1.0:
        return 1.0
    if abs(p_src_ham - p_dst_ham) < 1e-12:
        return p_ham

    p = min(max(p_ham, 1e-6), 1.0 - 1e-6)
    p_src = min(max(p_src_ham, 1e-6), 1.0 - 1e-6)
    p_dst = min(max(p_dst_ham, 1e-6), 1.0 - 1e-6)

    logit_p = math.log(p / (1.0 - p))
    logit_src = math.log(p_src / (1.0 - p_src))
    logit_dst = math.log(p_dst / (1.0 - p_dst))
    yeni_logit = logit_p - logit_src + logit_dst
    return 1.0 / (1.0 + math.exp(-yeni_logit))


def karar_ver(risk_olasiligi: float, esik_onay: float = 0.25, esik_red: float = 0.55) -> str:
    """Risk olasılığına ve eşiklere göre karar sınıfını döndürür."""
    if not (0.0 <= risk_olasiligi <= 1.0):
        raise ValueError("risk_olasiligi 0.0 ile 1.0 arasında olmalıdır.")
    if not (0.0 <= esik_onay < esik_red <= 1.0):
        raise ValueError("Eşikler geçersiz: 0 <= esik_onay < esik_red <= 1 olmalıdır.")

    if risk_olasiligi < esik_onay:
        return "Onayla"
    if risk_olasiligi < esik_red:
        return "Manuel İnceleme"
    return "Reddet"


def karar_detayi_olustur(
    risk_olasiligi: float,
    esik_onay: float = 0.25,
    esik_red: float = 0.55,
    uyarlanmis_taban_orani: float | None = None,
) -> KararDetayi:
    """Karar sınıfını ve kısa gerekçesini üretir."""
    karar = karar_ver(risk_olasiligi, esik_onay, esik_red)
    oran_yuzde = risk_olasiligi * 100
    senaryo_notu = (
        f" (%{uyarlanmis_taban_orani * 100:.1f} senaryo taban oranı ile)"
        if uyarlanmis_taban_orani is not None
        else ""
    )

    if karar == "Onayla":
        gerekce = (
            f"Tahmini temerrüt riski %{oran_yuzde:.1f}{senaryo_notu}; onay eşiğinin "
            f"(%{esik_onay * 100:.0f}) altında yer alıyor."
        )
    elif karar == "Manuel İnceleme":
        gerekce = (
            f"Tahmini temerrüt riski %{oran_yuzde:.1f}{senaryo_notu}; %{esik_onay * 100:.0f}-"
            f"%{esik_red * 100:.0f} ara bandında olduğu için ek inceleme önerilir."
        )
    else:
        gerekce = (
            f"Tahmini temerrüt riski %{oran_yuzde:.1f}{senaryo_notu}; red eşiğinin "
            f"(%{esik_red * 100:.0f}) üzerinde bulunuyor."
        )
    return KararDetayi(
        karar=karar,
        gerekce=gerekce,
        uyarlanmis_taban_orani=uyarlanmis_taban_orani,
    )


def onay_yolu_adimlari(
    karar: str,
    girdi_df,
    gelir_belgesi_var: bool = True,
    mevcut_taksit_tl: float = 0.0,
    aylik_gelir_tl: float = 0.0,
) -> list[str]:
    """Karar sınıfına ve mevcut girdilere göre onay yolunu iyileştirme adımları üretir."""
    if karar == "Onayla":
        return [
            "Mevcut risk profiliniz onay eşiğinin altında; gelir belgesi ve temel kimlik doğrulaması yeterlidir."
        ]

    adimlar: list[str] = []

    satir = None
    if girdi_df is not None and not getattr(girdi_df, "empty", True):
        satir = girdi_df.iloc[0]

    def _deger(alan: str, varsayilan):
        if satir is None or alan not in satir or satir[alan] is None:
            return varsayilan
        val = satir[alan]
        return varsayilan if val != val else val

    gecikme_sayisi = int(_deger("gecikme_sayisi", 0))
    limit_kullanim = float(_deger("limit_kullanim_orani", 0.0))
    odeme_orani = float(_deger("odeme_orani", 1.0))

    if gecikme_sayisi > 0:
        adimlar.append(
            f"Önümüzdeki dönemlerde son ödeme günlerini aksatmayarak gecikme geçmişini ({gecikme_sayisi} ay) sıfırlayın."
        )

    if limit_kullanim > 0.35:
        hedef_yuzde = 30
        mevcut_yuzde = round(limit_kullanim * 100)
        adimlar.append(
            f"Kart limit kullanım oranını %{mevcut_yuzde} seviyesinden %{hedef_yuzde} veya altına indirin."
        )

    if odeme_orani < 0.80:
        hedef_odeme_yuzde = 90
        mevcut_odeme_yuzde = round(odeme_orani * 100)
        adimlar.append(
            f"Dönem borcuna karşılık aylık ödeme oranını %{mevcut_odeme_yuzde} seviyesinden en az %{hedef_odeme_yuzde} düzeyine çıkarın."
        )

    if not gelir_belgesi_var:
        adimlar.append(
            "Bordro, vergi levhası veya SGK/emekli kaydı gibi resmi gelir belgelerini ekleyerek başvuruyu destekleyin."
        )

    if aylik_gelir_tl > 0 and mevcut_taksit_tl > 0:
        taksit_gelir_orani = mevcut_taksit_tl / aylik_gelir_tl
        if taksit_gelir_orani > 0.30:
            hedef_taksit = aylik_gelir_tl * 0.30
            azaltim_tl = max(0.0, mevcut_taksit_tl - hedef_taksit)
            adimlar.append(
                f"Mevcut aylık taksit yükünü yaklaşık {azaltim_tl:,.0f} TL azaltın veya talep edilen kredi tutarını/vadesini düşürün."
            )

    if not adimlar:
        adimlar.append(
            "Kredi tutarını veya vadesini daha muhafazakâr bir seviyeye çekerek taksit/gelir dengesini güçlendirin."
        )

    return adimlar


def _kaydir_dizi(p, kaynak_oran: float, hedef_oran: float):
    """taban_orani_duzelt'in dizi (numpy) sürümü."""
    import numpy as np

    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1 - 1e-6)
    logit = lambda x: np.log(x / (1 - x))
    z = logit(p) - logit(kaynak_oran) + logit(hedef_oran)
    return 1 / (1 + np.exp(-z))


def hedef_orana_gore_esik(y, p_ham, hedef_oran: float | None = None, kaynak_oran: float = EGITIM_TEMERRUT_ORANI,
                          yanlis_onay: float = 5.0, yanlis_ret: float = 1.0, ust_sinir: float = 0.50) -> float:
    """Maliyet-optimal onay eşiğini hedef popülasyonun temerrüt oranına göre hesaplar.

    y, p_ham: EĞİTİM verisindeki gerçek etiketler ve out-of-fold (ham, Tayvan oranına kalibre) olasılıklar.
    Hedef oran farklıysa olasılıklar logit kaydırmasıyla uyarlanır ve her örnek, hedef popülasyondaki sınıf
    payını yansıtacak şekilde ağırlıklandırılır (önem ağırlığı): temerrüt -> hedef/kaynak,
    temerrütsüz -> (1-hedef)/(1-kaynak). Hedef = kaynak ise ağırlıklar 1'dir (klasik eşik seçimi).
    """
    import numpy as np

    y = np.asarray(y)
    if hedef_oran is None or abs(hedef_oran - kaynak_oran) < 1e-9:
        p, w = np.asarray(p_ham, dtype=float), np.ones(len(y))
    else:
        p = _kaydir_dizi(p_ham, kaynak_oran, hedef_oran)
        w = np.where(y == 1, hedef_oran / kaynak_oran, (1 - hedef_oran) / (1 - kaynak_oran))
    adaylar = np.round(np.arange(0.01, ust_sinir, 0.01), 2)
    maliyet = [float((w * np.where(y == 1, yanlis_onay * (p < e), yanlis_ret * (p >= e))).sum()) for e in adaylar]
    return float(adaylar[int(np.argmin(maliyet))])
