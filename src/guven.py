"""Güven ve belirsizlik katmanı.

Model tek bir olasılık verir (ör. "%18 temerrüt riski"). Bu katman şu soruyu da yanıtlar:
"Bu sayıya ne kadar güvenebilirim?" Üç bağımsız kontrol yapar:

1. Konformal tahmin kümesi (sınıf koşullu / Mondrian split conformal)
   Her sınıf (temerrüt etmez / eder) için ayrı eşik seçilir. Sonuç bir küme olur:
   {0} net "temerrüt beklenmiyor", {1} net "temerrüt bekleniyor", {0, 1} model kararsız.
   Garanti: değiş-tokuş edilebilirlik (exchangeability) varsayımı altında gerçek sınıf, her sınıf için
   ayrı ayrı en az 1-alfa olasılıkla kümenin içindedir. Önemli olan, temerrüt eden müşterilerin de
   %90 kapsanmasının garanti edilmesidir; sınıf payı değişse bile (ör. Tayvan %22 -> Türkiye %5,7)
   p(x|y) aynı kaldığı sürece bu garanti bozulmaz.

2. Benzer müşterilerde gözlenen oran (olasılık aralığı)
   Eğitim verisinde (out-of-fold) model olasılığı bu başvuruya en yakın k müşterinin gerçek
   temerrüt oranı ve Wilson %95 güven aralığı.

3. Kapsam kontrolü (dağılım dışı uyarısı)
   Girdi eğitim verisinin kapsadığı aralıkta mı? (ör. UCI verisinde en küçük yaş 21; Türkiye'de
   kredi başvurusu 18 yaşından yapılabilir.) Tek tek özellik aralıklarına ek olarak çok değişkenli
   nadirlik için Isolation Forest kullanılır.

Bu üçü birleşip "Yüksek / Orta / Düşük" güven seviyesi verir. Düşük güvende otomatik onay ya da ret
yerine insan incelemesi önerilir (`guvenli_karar`).

Sınırlılıklar `docs/guven_katmani.md` içinde.
"""
from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decision_support import (EGITIM_TEMERRUT_ORANI, OOF_YOLU, ham_veri_yolu,  # noqa: E402
                              taban_orani_duzelt)
from features import OZELLIK_SIRASI, oransal_ozellikler  # noqa: E402

ALFA_VARSAYILAN = 0.10          # %90 güven
KOMSU_SAYISI = 1000             # benzer müşteri penceresi
ISOLATION_SINIR_YUZDE = 2.0     # eğitim skorlarının en nadir %2'si "sınırda"
UC_DEGER_YUZDESI = (0.1, 99.9)  # özellik başına "sınırda" bandı

OZELLIK_ADLARI = {
    "limit_kullanim_orani": "Limit kullanım oranı",
    "odeme_orani": "Ödeme oranı",
    "gecikme_sayisi": "Gecikme sayısı",
    "en_uzun_gecikme": "En uzun gecikme",
    "son_ay_gecikme": "Son ay gecikme",
    "AGE": "Yaş",
}

KUME_ETIKETLERI = {
    (0,): "Net: temerrüt beklenmiyor",
    (1,): "Net: temerrüt bekleniyor",
    (0, 1): "Belirsiz: model iki sonuç arasında kararsız",
    (): "Tanımsız: profil hiçbir sınıfa benzemiyor",
}


# --------------------------------------------------------------------------- yardımcılar
def kantil(skorlar, alfa: float) -> float:
    """Sonlu örnek düzeltmeli konformal kantil: ceil((n+1)(1-alfa))'ıncı en küçük skor.

    Örnek sayısı yetmezse sonsuz döner (küme o sınıf için her zaman dahil eder).
    """
    s = np.sort(np.asarray(skorlar, dtype=float))
    n = len(s)
    k = math.ceil((n + 1) * (1 - alfa))
    return math.inf if k > n else float(s[k - 1])


def wilson_araligi(temerrut: float, n: int, z: float = 1.96) -> tuple[float, float]:
    """Oran için Wilson güven aralığı. n = 0 ise tüm aralık (0, 1)."""
    if n <= 0:
        return 0.0, 1.0
    p = temerrut / n
    payda = 1 + z * z / n
    merkez = (p + z * z / (2 * n)) / payda
    yari = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / payda
    return max(0.0, merkez - yari), min(1.0, merkez + yari)


@dataclass
class GuvenSonucu:
    tahmin_kumesi: tuple
    kume_etiketi: str
    kapsam: str                       # "Uygun" | "Sınırda" | "Dışında"
    kapsam_notlari: list = field(default_factory=list)
    guven_seviyesi: str = "Orta"      # "Yüksek" | "Orta" | "Düşük"
    gozlenen_oran: float = 0.0        # benzer müşterilerde gözlenen temerrüt oranı
    aralik_alt: float = 0.0
    aralik_ust: float = 1.0
    benzer_sayisi: int = 0
    alfa: float = ALFA_VARSAYILAN
    aciklama: str = ""


def guven_seviyesi_belirle(kume: tuple, kapsam: str) -> str:
    """Küme ve kapsam kontrolünden güven seviyesi çıkarır."""
    if kapsam == "Dışında" or len(kume) == 0:
        return "Düşük"
    if len(kume) == 1:
        return "Yüksek" if kapsam == "Uygun" else "Orta"
    # iki sınıf da kümede: model kararsız
    return "Orta" if kapsam == "Uygun" else "Düşük"


def guvenli_karar(karar: str, guven_seviyesi: str) -> tuple[str, str | None]:
    """Düşük güvende otomatik onay/ret yerine insan incelemesi önerir (reject option).

    Dönüş: (karar, not). Karar değişmediyse not None'dır.
    """
    if guven_seviyesi == "Düşük" and karar != "Manuel İnceleme":
        return "Manuel İnceleme", (
            f"Model '{karar}' dedi ancak bu başvuru için güven düşük; otomatik karar yerine insan incelemesi önerilir."
        )
    return karar, None


# --------------------------------------------------------------------------- ana sınıf
class GuvenKatmani:
    """Eğitim verisinden kurulur; tek başvuru ya da toplu tablo için güven bilgisi üretir."""

    def __init__(self, p_oof, y_oof, X_egitim: pd.DataFrame):
        from sklearn.ensemble import IsolationForest

        p = np.asarray(p_oof, dtype=float)
        y = np.asarray(y_oof).astype(int)
        if len(p) != len(y) or len(p) != len(X_egitim):
            raise ValueError("p_oof, y_oof ve X_egitim aynı uzunlukta olmalıdır.")
        # Konformal skorlar: etiket k için skor = 1 - p_k
        self._skor0 = np.sort(p[y == 0])          # 1 - (1-p) = p
        self._skor1 = np.sort(1 - p[y == 1])      # 1 - p
        # Yerel gözlenen oran için p'ye göre sıralı OOF
        sira = np.argsort(p, kind="stable")
        self._p_sirali = p[sira]
        self._y_sirali = y[sira]
        # Kapsam kontrolü
        X = X_egitim[OZELLIK_SIRASI]
        self._min = X.min()
        self._max = X.max()
        self._alt, self._ust = (X.quantile(q / 100) for q in UC_DEGER_YUZDESI)
        self._if = IsolationForest(n_estimators=200, random_state=42, n_jobs=-1).fit(X)
        self._if_esik = float(np.percentile(self._if.score_samples(X), ISOLATION_SINIR_YUZDE))

    # ---- kurulum
    @classmethod
    def egitimden_kur(cls) -> "GuvenKatmani":
        """`train.py` ile aynı bölmeyi kullanıp eğitim verisi ve OOF olasılıklarından kurar."""
        from sklearn.model_selection import train_test_split

        hedef = "default.payment.next.month"
        df = pd.read_csv(ham_veri_yolu())
        egitim, _ = train_test_split(df, test_size=0.20, random_state=42, stratify=df[hedef])
        oof = np.load(OOF_YOLU)
        if not np.array_equal(oof["y"], egitim[hedef].values):
            raise RuntimeError("OOF etiketleri eğitim verisiyle uyuşmuyor; önce `python src/train.py` çalıştırın.")
        return cls(oof["p"], oof["y"], oransal_ozellikler(egitim))

    # ---- 1) konformal küme
    def esikler(self, alfa: float = ALFA_VARSAYILAN) -> tuple[float, float]:
        return kantil(self._skor0, alfa), kantil(self._skor1, alfa)

    def kume_maskeleri(self, p, alfa: float = ALFA_VARSAYILAN):
        """Her olasılık için (sınıf 0 kümede mi, sınıf 1 kümede mi) boolean dizileri."""
        p = np.asarray(p, dtype=float)
        q0, q1 = self.esikler(alfa)
        return p <= q0, (1 - p) <= q1

    def tahmin_kumesi(self, p_ham: float, alfa: float = ALFA_VARSAYILAN) -> tuple:
        in0, in1 = self.kume_maskeleri(np.array([p_ham]), alfa)
        return tuple(k for k, var in ((0, bool(in0[0])), (1, bool(in1[0]))) if var)

    # ---- 2) benzer müşterilerde gözlenen oran
    def benzer_aralik(self, p_ham: float, k: int = KOMSU_SAYISI) -> tuple[float, float, float, int]:
        n = len(self._p_sirali)
        k = min(k, n)
        konum = int(np.searchsorted(self._p_sirali, p_ham))
        alt = int(np.clip(konum - k // 2, 0, n - k))
        pencere = self._y_sirali[alt:alt + k]
        a, u = wilson_araligi(float(pencere.sum()), k)
        return float(pencere.mean()), a, u, k

    # ---- 3) kapsam kontrolü
    def kapsam_kontrolu(self, X: pd.DataFrame) -> pd.DataFrame:
        """Her satır için kapsam ("Uygun" / "Sınırda" / "Dışında") ve nedenleri."""
        X = X[OZELLIK_SIRASI]
        disarda = (X < self._min) | (X > self._max)
        sinirda = (X < self._alt) | (X > self._ust)
        nadir = self._if.score_samples(X) < self._if_esik
        sonuc, notlar = [], []
        for i in range(len(X)):
            n_i = []
            for ad in OZELLIK_SIRASI:
                d = X.iloc[i][ad]
                if disarda.iloc[i][ad]:
                    n_i.append(f"{OZELLIK_ADLARI[ad]} = {d:g}: eğitim verisinin aralığı dışında "
                               f"({self._min[ad]:g}-{self._max[ad]:g}); model bu bölgede öğrenmedi.")
                elif sinirda.iloc[i][ad]:
                    n_i.append(f"{OZELLIK_ADLARI[ad]} = {d:g}: eğitim verisinde çok nadir "
                               f"(%{UC_DEGER_YUZDESI[0]}-%{UC_DEGER_YUZDESI[1]} bandının dışında).")
            if disarda.iloc[i].any():
                durum = "Dışında"
            elif sinirda.iloc[i].any() or nadir[i]:
                durum = "Sınırda"
                if nadir[i] and not sinirda.iloc[i].any():
                    n_i.append("Özelliklerin birlikte oluşturduğu profil eğitim verisinde nadir görülüyor.")
            else:
                durum = "Uygun"
            sonuc.append(durum)
            notlar.append(n_i)
        return pd.DataFrame({"kapsam": sonuc, "kapsam_notlari": notlar}, index=X.index)

    # ---- tek başvuru
    def degerlendir(self, X_satir: pd.DataFrame, p_ham: float, hedef_oran: float | None = None,
                    alfa: float = ALFA_VARSAYILAN) -> GuvenSonucu:
        """Tek başvuru için güven bilgisi.

        p_ham: modelin (Tayvan taban oranına kalibre) ham olasılığı. Küme ve aralık bu ölçekte hesaplanır.
        hedef_oran: verilirse (Türkiye senaryosu) gözlenen oran ve aralık uçları aynı logit kaydırmasıyla uyarlanır.
        """
        kume = self.tahmin_kumesi(p_ham, alfa)
        kc = self.kapsam_kontrolu(X_satir.iloc[[0]]).iloc[0]
        oran, alt, ust, n = self.benzer_aralik(p_ham)
        if hedef_oran is not None:
            oran, alt, ust = (taban_orani_duzelt(v, EGITIM_TEMERRUT_ORANI, hedef_oran) for v in (oran, alt, ust))
        seviye = guven_seviyesi_belirle(kume, kc["kapsam"])

        yuzde = round((1 - alfa) * 100)
        if kume == (0,) or kume == (1,):
            kume_metni = (f"Her iki sınıf için ayrı ayrı %{yuzde} güvenle yalnızca "
                          f"'{'temerrüt etmez' if kume == (0,) else 'temerrüt eder'}' sonucu kalıyor.")
        elif kume == (0, 1):
            kume_metni = (f"%{yuzde} güvenle 'temerrüt eder' ve 'etmez' sonuçlarından hiçbiri dışlanamıyor; "
                          "model bu profilde kararsız.")
        else:
            kume_metni = "Model bu profil için hiçbir sonuca yeterli benzerlik bulamadı."
        return GuvenSonucu(
            tahmin_kumesi=kume, kume_etiketi=KUME_ETIKETLERI[kume], kapsam=kc["kapsam"],
            kapsam_notlari=list(kc["kapsam_notlari"]), guven_seviyesi=seviye,
            gozlenen_oran=oran, aralik_alt=alt, aralik_ust=ust, benzer_sayisi=n, alfa=alfa,
            aciklama=kume_metni,
        )

    # ---- toplu
    def toplu(self, X: pd.DataFrame, p_ham, alfa: float = ALFA_VARSAYILAN) -> pd.DataFrame:
        """Tablo için küme, kapsam ve güven seviyesi."""
        in0, in1 = self.kume_maskeleri(p_ham, alfa)
        kc = self.kapsam_kontrolu(X)
        kumeler = [tuple(k for k, v in ((0, a), (1, b)) if v) for a, b in zip(in0, in1)]
        return pd.DataFrame({
            "kume": [KUME_ETIKETLERI[k] for k in kumeler],
            "kume_boyutu": [len(k) for k in kumeler],
            "kapsam": kc["kapsam"].values,
            "guven": [guven_seviyesi_belirle(k, c) for k, c in zip(kumeler, kc["kapsam"])],
        }, index=X.index)
