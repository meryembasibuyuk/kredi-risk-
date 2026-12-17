"""Türkiye'ye özgü sentetik kredi risk veri seti üretimi.

Neden sentetik veri?
Türkiye'de birey bazlı, kamuya açık bir temerrüt veri seti yoktur. UCI verisi (Tayvan, 2005) davranışsal
ilişkiyi öğretir; ancak yaş dağılımı, taban temerrüt oranı ve banka/vade koşulları Türkiye'ye özgüdür.
Bu betik, UCI'daki para biriminden bağımsız 5 davranışsal özelliği korur, yaşı Türkiye'ye uyarlar,
etiketı BDDK takip oranına logit kaydırmasıyla taşır ve banka/vade/faiz gibi karar destek alanlarını
data/external/ dosyalarından türetir.

Tasarım kararı: Modelin beklediği 6 özellik (features.OZELLIK_SIRASI) BOZULMAZ. Ek alanlar (banka, vade,
faiz, taksit_gelir_orani) yalnızca karar destek ve raporlama içindir; modele girmez.

Çalıştırma (proje kökünden):
    python src/sentetik_veri.py
    python src/sentetik_veri.py --n 30000 --hedef-oran ihtiyac --seed 7
    python src/sentetik_veri.py --hedef-oran 0.0675 --ek-alan yok

Çıktı: data/sentetik/turkiye_sentetik.csv (+ özet istatistikler stdout'a)
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decision_support import KOK, _kaydir_dizi, ham_veri_yolu  # noqa: E402
from features import OZELLIK_SIRASI, oransal_ozellikler  # noqa: E402
from train import yeni_model  # noqa: E402

UCI_HEDEF = "default.payment.next.month"
SENTETIK_DIZIN = os.path.join(KOK, "data", "sentetik")
SENTETIK_YOL = os.path.join(SENTETIK_DIZIN, "turkiye_sentetik.csv")
EXTERNAL_DIZIN = os.path.join(KOK, "data", "external")

# BDDK takip oranları (data/external/bddk_takip_oranlari.csv ile aynı; dosya yoksa yedek)
BDDK_YEDEK = {"kredi_karti": 0.0570, "ihtiyac_kredisi": 0.0675, "sektor_ortalamasi": 0.0320}
HEDEF_ORAN_SECENEKLERI = {"kart": "kredi_karti", "ihtiyac": "ihtiyac_kredisi", "sektor": "sektor_ortalamasi"}

# Banka şartları dosyasındaki kolonlar
BANKA_KOLONLARI = [
    "banka", "urun", "min_yas", "gelir_belgesi_gerekli", "azami_vade_ay_banka",
    "azami_taksit_gelir_orani", "referans_faiz_yuzde", "faiz_tarihi", "faiz_tutar_tl",
    "faiz_vade_ay", "ek_sartlar", "kaynak_durumu", "kaynak_kural_url", "kaynak_faiz_url",
    "erisim_tarihi",
]

# BDDK vade kuralları (data/external/bddk_vade_kurallari.csv)
VADE_KURALI_YEDEK = [(0, 125000, 36), (125000, 250000, 24), (250000, np.inf, 12)]


# --------------------------------------------------------------------------------------
# Yardımcılar
# --------------------------------------------------------------------------------------
def _dosya_oku(ad: str) -> pd.DataFrame | None:
    """data/external/ altındaki CSV'yi okur; yoksa None döner (betik yedek değerlerle çalışır)."""
    yol = os.path.join(EXTERNAL_DIZIN, ad)
    if not os.path.exists(yol):
        return None
    return pd.read_csv(yol)


def bddk_oranlari() -> dict:
    """BDDK takip oranlarını data/external/bddk_takip_oranlari.csv'den okur; yoksa yedeği kullanır."""
    df = _dosya_oku("bddk_takip_oranlari.csv")
    if df is None or "urun" not in df.columns or "takip_orani_yuzde" not in df.columns:
        return dict(BDDK_YEDEK)
    oranlar = dict(BDDK_YEDEK)
    for _, satir in df.iterrows():
        urun = str(satir["urun"]).strip()
        try:
            oranlar[urun] = float(satir["takip_orani_yuzde"]) / 100.0
        except (TypeError, ValueError):
            continue
    return oranlar


def vade_kurallari() -> list[tuple[float, float, int]]:
    """BDDK vade kurallarını okur; yoksa yedeği kullanır."""
    df = _dosya_oku("bddk_vade_kurallari.csv")
    if df is None or not {"tutar_alt_tl", "tutar_ust_tl", "azami_vade_ay"}.issubset(df.columns):
        return list(VADE_KURALI_YEDEK)
    kurallar = []
    for _, satir in df.iterrows():
        alt = float(satir["tutar_alt_tl"])
        ust = float(satir["tutar_ust_tl"]) if pd.notna(satir["tutar_ust_tl"]) else np.inf
        vade = int(satir["azami_vade_ay"])
        kurallar.append((alt, ust, vade))
    return kurallar or list(VADE_KURALI_YEDEK)


def banka_sartlari() -> pd.DataFrame | None:
    """Banka şartlarını okur; yoksa None döner (ek alanlar üretilmez)."""
    df = _dosya_oku("banka_sartlari.csv")
    if df is None:
        # Dosya adı farklı olabilir: ilk .csv'yi dene
        if os.path.isdir(EXTERNAL_DIZIN):
            for ad in sorted(os.listdir(EXTERNAL_DIZIN)):
                if ad.endswith(".csv") and "banka" in ad.lower():
                    return pd.read_csv(os.path.join(EXTERNAL_DIZIN, ad))
        return None
    return df


# --------------------------------------------------------------------------------------
# 1) Davranışsal özellikler: UCI'dan bootstrap
# --------------------------------------------------------------------------------------
def uci_davranissal_ozellikler(uci: pd.DataFrame) -> pd.DataFrame:
    """UCI'dan 6 özelliği üretir; davranışsal 5'ini döndürür (AGE hariç)."""
    X = oransal_ozellikler(uci)
    return X.drop(columns=["AGE"])


def davranissal_ornekle(X_uci: pd.DataFrame, n: int, rng: np.random.Generator) -> pd.DataFrame:
    """UCI davranışsal özelliklerinden (5 sütun) n adet bootstrap örneği çeker."""
    idx = rng.integers(0, len(X_uci), size=n)
    return X_uci.iloc[idx].reset_index(drop=True)


# --------------------------------------------------------------------------------------
# 2) Yaş: UCI dağılımını 18'e kaydır (TÜİK verisi yoksa makul yaklaşım)
# --------------------------------------------------------------------------------------
def yas_uret(n: int, yas_kaynak: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """UCI yaş dağılımından örnekler; 18'in altını 18'e çeker, üst sınırı 75 yapar.

    Not: TÜİK yaş dağılımı elimizde yok. UCI yaşı (21-79) Türkiye için makul bir vekil; 18-20 arası
    banka min_yas=18 kuralına uygun olarak eklenir (UCI'da bu bant yoktu).
    """
    yas = rng.choice(yas_kaynak, size=n, replace=True).astype(float)
    yas = np.clip(yas, 18, 75)
    # 18-20 bandını yapay olarak doldur (UCI'da yok; Türkiye'de genç başvuru var)
    genc = rng.random(n) < 0.08
    yas[genc] = rng.integers(18, 21, size=int(genc.sum()))
    return yas


# --------------------------------------------------------------------------------------
# 3) Etiket: model olasılığı + logit kaydırması + Bernoulli
# --------------------------------------------------------------------------------------
def etiket_uret(
    X: pd.DataFrame,
    model,
    kaynak_oran: float,
    hedef_oran: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    """Modelin P(temerrüt|X) çıktısını hedef taban orana kaydırır, Bernoulli ile etiket çeker.

    Döndürür: (y, p_uyarlanmis)
    """
    p_ham = model.predict_proba(X[OZELLIK_SIRASI])[:, 1]
    p_uyarli = _kaydir_dizi(p_ham, kaynak_oran, hedef_oran)
    y = (rng.random(len(p_uyarli)) < p_uyarli).astype(int)
    return y, p_uyarli


# --------------------------------------------------------------------------------------
# 4) Ek alanlar: banka, vade, faiz, taksit/gelir oranı
# --------------------------------------------------------------------------------------
def _vade_sec(tutar: float, kurallar: list[tuple[float, float, int]], rng: np.random.Generator) -> int:
    """BDDK vade kuralına göre azami vadeyi bulur, 1..azami arası rastgele vade seçer."""
    azami = 12
    for alt, ust, v in kurallar:
        if alt <= tutar < ust:
            azami = v
            break
    return int(rng.integers(1, azami + 1))


def ek_alanlar_uret(
    df: pd.DataFrame,
    banka_df: pd.DataFrame | None,
    kurallar: list[tuple[float, float, int]],
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Karar destek için banka, vade, faiz, taksit/gelir oranı ekler. Model bu alanları kullanmaz."""
    n = len(df)
    if banka_df is None or banka_df.empty:
        return df

    # Geçerli banka satırları (faizi olan veya olmayan; faiz yoksa NaN)
    b = banka_df.copy()
    b["referans_faiz_yuzde"] = pd.to_numeric(b.get("referans_faiz_yuzde"), errors="coerce")
    b["azami_vade_ay_banka"] = pd.to_numeric(b.get("azami_vade_ay_banka"), errors="coerce")
    b["azami_taksit_gelir_orani"] = pd.to_numeric(b.get("azami_taksit_gelir_orani"), errors="coerce")

    secim = rng.integers(0, len(b), size=n)
    df = df.copy()
    df["banka"] = b["banka"].to_numpy()[secim]
    df["referans_faiz_yuzde"] = b["referans_faiz_yuzde"].to_numpy()[secim]
    df["azami_vade_ay_banka"] = b["azami_vade_ay_banka"].to_numpy()[secim]
    df["azami_taksit_gelir_orani"] = b["azami_taksit_gelir_orani"].to_numpy()[secim]

    # Rastgele kredi tutarı (10.000 - 250.000 TL), BDDK vade kuralına göre vade
    tutar = rng.integers(10_000, 250_001, size=n).astype(float)
    df["kredi_tutari_tl"] = tutar
    df["vade_ay"] = [_vade_sec(t, kurallar, rng) for t in tutar]

    # Banka azami vadesi varsa onu da uygula
    banka_azami = df["azami_vade_ay_banka"].fillna(np.inf).astype(float)
    df["vade_ay"] = np.minimum(df["vade_ay"], banka_azami).astype(int)

    # Aylık taksit (basit eşit taksit; faiz yoksa anapara/vade)
    faiz_aylik = df["referans_faiz_yuzde"].fillna(0.0) / 100.0
    vade = df["vade_ay"].clip(lower=1)
    df["aylik_taksit_tl"] = np.where(
        faiz_aylik > 0,
        df["kredi_tutari_tl"] * faiz_aylik / (1 - (1 + faiz_aylik) ** (-vade)),
        df["kredi_tutari_tl"] / vade,
    )
    # Taksit/gelir oranı: gelir sentetik (30.000-150.000 TL/ay)
    gelir = rng.integers(30_000, 150_001, size=n).astype(float)
    df["aylik_gelir_tl"] = gelir
    df["taksit_gelir_orani"] = (df["aylik_taksit_tl"] / gelir).clip(0, 2)
    return df


# --------------------------------------------------------------------------------------
# Ana akış
# --------------------------------------------------------------------------------------
def uret(
    n: int = 10_000,
    hedef_oran: float | None = None,
    hedef_oran_adi: str = "kart",
    seed: int = 42,
    ek_alan: bool = True,
) -> tuple[pd.DataFrame, dict]:
    """Sentetik veriyi üretir; (df, özet) döndürür."""
    rng = np.random.default_rng(seed)
    oranlar = bddk_oranlari()

    if hedef_oran is None:
        hedef_oran = oranlar.get(HEDEF_ORAN_SECENEKLERI.get(hedef_oran_adi, "kredi_karti"), oranlar["kredi_karti"])
    if not (0 < hedef_oran < 1):
        raise ValueError(f"hedef_oran 0-1 arasında olmalı: {hedef_oran}")

    # UCI ham verisi
    uci_yol = ham_veri_yolu()
    if not os.path.exists(uci_yol):
        raise FileNotFoundError(f"UCI ham verisi bulunamadı: {uci_yol}")
    uci = pd.read_csv(uci_yol)
    X_uci = uci_davranissal_ozellikler(uci)
    kaynak_oran = float(uci[UCI_HEDEF].mean())

    # Model (üretimdeki kalibre RF)
    model = yeni_model("isotonic").fit(oransal_ozellikler(uci)[OZELLIK_SIRASI], uci[UCI_HEDEF].astype(int))

    # Davranışsal + yaş
    davranis = davranissal_ornekle(X_uci, n, rng)
    yas = yas_uret(n, uci["AGE"].to_numpy(), rng)
    X = davranis.copy()
    X["AGE"] = yas
    X = X[OZELLIK_SIRASI].reset_index(drop=True)

    # Etiket
    y, p_uyarli = etiket_uret(X, model, kaynak_oran, hedef_oran, rng)
    X["temerrut"] = y

    # Ek alanlar
    if ek_alan:
        X = ek_alanlar_uret(X, banka_sartlari(), vade_kurallari(), rng)

    ozet = {
        "n": int(n),
        "seed": int(seed),
        "kaynak_oran_uci": round(kaynak_oran, 4),
        "hedef_oran": round(float(hedef_oran), 4),
        "hedef_oran_adi": hedef_oran_adi,
        "gozlenen_temerrut_orani": round(float(y.mean()), 4),
        "yas_ort": round(float(yas.mean()), 1),
        "yas_min": int(yas.min()),
        "yas_max": int(yas.max()),
        "ozellikler": OZELLIK_SIRASI,
        "ek_alan": bool(ek_alan),
    }
    return X, ozet


def main() -> None:
    ap = argparse.ArgumentParser(description="Türkiye'ye özgü sentetik kredi risk veri seti üretir.")
    ap.add_argument("--n", type=int, default=10_000, help="Kayıt sayısı (varsayılan 10000)")
    ap.add_argument("--hedef-oran", default="kart",
                    choices=list(HEDEF_ORAN_SECENEKLERI.keys()) + ["ozel"],
                    help="BDDK takip oranı seçeneği: kart/ihtiyac/sektor veya 'ozel'")
    ap.add_argument("--ozel-oran", type=float, default=None,
                    help="--hedef-oran ozel ise kullanılacak 0-1 arası oran")
    ap.add_argument("--seed", type=int, default=42, help="Rastgelelik tohumu")
    ap.add_argument("--ek-alan", choices=["var", "yok"], default="var",
                    help="Banka/vade/faiz ek alanları eklensin mi?")
    ap.add_argument("--cikti", default=SENTETIK_YOL, help="Çıktı CSV yolu")
    args = ap.parse_args()

    hedef_oran = None
    if args.hedef_oran == "ozel":
        if args.ozel_oran is None:
            raise SystemExit("--hedef-oran ozel için --ozel-oran 0-1 arası değer gerekli.")
        hedef_oran = float(args.ozel_oran)

    df, ozet = uret(
        n=args.n,
        hedef_oran=hedef_oran,
        hedef_oran_adi=args.hedef_oran,
        seed=args.seed,
        ek_alan=(args.ek_alan == "var"),
    )

    os.makedirs(os.path.dirname(args.cikti), exist_ok=True)
    df.to_csv(args.cikti, index=False)

    print("Sentetik veri yazıldı:", args.cikti)
    print(f"  Kayıt: {ozet['n']} | Seed: {ozet['seed']}")
    print(f"  UCI kaynak temerrüt oranı: {ozet['kaynak_oran_uci']:.4f}")
    print(f"  Hedef oran ({ozet['hedef_oran_adi']}): {ozet['hedef_oran']:.4f} | "
          f"Gözlenen: {ozet['gozlenen_temerrut_orani']:.4f}")
    print(f"  Yaş: ort {ozet['yas_ort']} [{ozet['yas_min']}, {ozet['yas_max']}]")
    print(f"  Ek alanlar: {'var' if ozet['ek_alan'] else 'yok'}")
    print(f"  Kolonlar: {', '.join(df.columns.tolist())}")


if __name__ == "__main__":
    main()