"""Dış doğrulama: ikinci veri seti (Give Me Some Credit) ile ortak özellik alt kümesinde karşılaştırma.

Çalıştırma (proje kökünden):
    python src/dis_dogrulama.py
    python src/dis_dogrulama.py --gmsc data/raw/GiveMeSomeCredit/cs-training.csv --ornek 400

Neden ortak alt küme?
UCI (Tayvan, 2005) ve Give Me Some Credit (GMSC, ABD, 2011) farklı sütunlara sahiptir; üretimdeki 6 özellikli
model doğrudan aktarılamaz. İki veri setinde de anlamı karşılaştırılabilir olan 4 oransal özellik seçilir
(limit_kullanim_orani, gecikme_sayisi, en_uzun_gecikme, AGE) ve AYNI model yapısı (train.yeni_model) iki veri
setinde ayrı ayrı eğitilir. Üç soru yanıtlanır:
  1. Her veri setinde kendi içinde performans (bağımsız test kümesi, bootstrap güven aralığı).
  2. Aktarım: bir veri setinde eğitilen model diğerinde ne kadar çalışır (ROC-AUC, kalibrasyon)?
  3. Açıklama tutarlılığı: SHAP özellik önem sıralaması ve etki yönü iki veri setinde aynı mı?

Çıktılar: reports/dis_dogrulama.md, reports/dis_dogrulama.json, reports/dis_dogrulama_shap.png
Üretimdeki model (models/) bu betikle DEĞİŞTİRİLMEZ.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import warnings
from datetime import date

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from scipy.stats import kendalltau, spearmanr  # noqa: E402
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score, roc_curve  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decision_support import KOK, _kaydir_dizi, ham_veri_yolu  # noqa: E402
from features import oransal_ozellikler  # noqa: E402
from train import yeni_model  # noqa: E402

UCI_HEDEF = "default.payment.next.month"
GMSC_YOLU = os.path.join(KOK, "data", "raw", "GiveMeSomeCredit", "cs-training.csv")
RAPOR = os.path.join(KOK, "reports")

ORTAK = ["limit_kullanim_orani", "gecikme_sayisi", "en_uzun_gecikme", "AGE"]
ADLAR = {
    "limit_kullanim_orani": "Limit kullanım oranı",
    "gecikme_sayisi": "Gecikme sayısı",
    "en_uzun_gecikme": "En uzun gecikme",
    "AGE": "Yaş",
}

GMSC_HEDEF = "SeriousDlqin2yrs"
GMSC_KULLANIM = "RevolvingUtilizationOfUnsecuredLines"
GMSC_YAS = "age"
GMSC_30 = "NumberOfTime30-59DaysPastDueNotWorse"
GMSC_60 = "NumberOfTime60-89DaysPastDueNotWorse"
GMSC_90 = "NumberOfTimes90DaysLate"
GMSC_GEREKLI = [GMSC_HEDEF, GMSC_KULLANIM, GMSC_YAS, GMSC_30, GMSC_60, GMSC_90]


# --------------------------------------------------------------------------------------
# Özellik eşlemesi
# --------------------------------------------------------------------------------------
def uci_ortak_ozellikler(df: pd.DataFrame) -> pd.DataFrame:
    """UCI ham sütunlarından ortak 4 özelliği üretir (üretimdeki features.py ile aynı tanımlar).

    en_uzun_gecikme, GMSC'deki 3 kademeli ölçekle (30-59 gün=1, 60-89 gün=2, 90+ gün=3) karşılaştırılabilsin diye
    en fazla 3'e sınırlanır.
    """
    X = oransal_ozellikler(df)[ORTAK].copy()
    X["en_uzun_gecikme"] = X["en_uzun_gecikme"].clip(upper=3)
    return X.astype(float)


def gmsc_hazirla(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, dict]:
    """GMSC (cs-training.csv) verisini temizler ve ortak özelliklere çevirir.

    Eşleme:
      limit_kullanim_orani <- RevolvingUtilizationOfUnsecuredLines (0-2 aralığına sınırlanır)
      gecikme_sayisi       <- 30-59 + 60-89 + 90+ gün gecikme sayılarının toplamı (en fazla 6)
      en_uzun_gecikme      <- 90+ gün ise 3, 60-89 gün ise 2, 30-59 gün ise 1, yoksa 0
      AGE                  <- age
    Temizlik: gecikme sütunlarındaki 96/98 değerleri gerçek sayı değil yer tutucu koddur; bu satırlar çıkarılır.
    Yaşı 18'in altında olan satırlar çıkarılır.
    """
    eksik = [c for c in GMSC_GEREKLI if c not in df.columns]
    if eksik:
        raise ValueError(f"GMSC dosyasında beklenen sütunlar yok: {eksik}. Kaggle'daki cs-training.csv kullanılmalı.")

    ham = len(df)
    df = df.dropna(subset=[GMSC_HEDEF])
    if len(df) == 0:
        raise ValueError(f"{GMSC_HEDEF} sütunu boş. Hedefi dolu olan cs-training.csv gerekli (cs-test.csv hedefsizdir).")
    hedefli = len(df)

    yer_tutucu = (df[[GMSC_30, GMSC_60, GMSC_90]] >= 96).any(axis=1)
    kucuk_yas = df[GMSC_YAS] < 18
    bos = df[[GMSC_KULLANIM, GMSC_YAS, GMSC_30, GMSC_60, GMSC_90]].isna().any(axis=1)
    gecerli = ~(yer_tutucu | kucuk_yas | bos)
    df = df[gecerli]

    d30, d60, d90 = df[GMSC_30], df[GMSC_60], df[GMSC_90]
    X = pd.DataFrame(
        {
            "limit_kullanim_orani": df[GMSC_KULLANIM].clip(0, 2),
            "gecikme_sayisi": (d30 + d60 + d90).clip(upper=6),
            "en_uzun_gecikme": np.where(d90 > 0, 3, np.where(d60 > 0, 2, np.where(d30 > 0, 1, 0))),
            "AGE": df[GMSC_YAS],
        },
        index=df.index,
    )[ORTAK].astype(float)
    y = df[GMSC_HEDEF].astype(int)
    notlar = {
        "ham_kayit": int(ham),
        "hedefli_kayit": int(hedefli),
        "yer_tutucu_96_98_cikarilan": int((yer_tutucu & ~kucuk_yas & ~bos).sum()),
        "yas_18_alti_cikarilan": int(kucuk_yas.sum()),
        "eksik_deger_cikarilan": int((bos & ~yer_tutucu & ~kucuk_yas).sum()),
        "kalan_kayit": int(len(df)),
        "temerrut_orani": round(float(y.mean()), 4),
    }
    return X, y, notlar


# --------------------------------------------------------------------------------------
# Metrikler
# --------------------------------------------------------------------------------------
def ece_hesapla(y, p, kutu: int = 10) -> float:
    """Eşit frekanslı kutularla beklenen kalibrasyon hatası."""
    y, p = np.asarray(y, dtype=float), np.asarray(p, dtype=float)
    sira = np.argsort(p)
    toplam = 0.0
    for idx in np.array_split(sira, kutu):
        if len(idx):
            toplam += len(idx) / len(y) * abs(p[idx].mean() - y[idx].mean())
    return float(toplam)


def metrikler(y, p, boot: int = 200, seed: int = 42) -> dict:
    y, p = np.asarray(y), np.asarray(p)
    auc = roc_auc_score(y, p)
    fpr, tpr, _ = roc_curve(y, p)
    rng = np.random.default_rng(seed)
    aucler = []
    for _ in range(boot):
        i = rng.integers(0, len(y), len(y))
        if y[i].min() != y[i].max():
            aucler.append(roc_auc_score(y[i], p[i]))
    alt, ust = np.percentile(aucler, [2.5, 97.5]) if aucler else (np.nan, np.nan)
    return {
        "n": int(len(y)),
        "temerrut_orani": round(float(y.mean()), 4),
        "roc_auc": round(float(auc), 4),
        "roc_auc_ga": [round(float(alt), 4), round(float(ust), 4)],
        "pr_auc": round(float(average_precision_score(y, p)), 4),
        "ks": round(float((tpr - fpr).max()), 4),
        "brier": round(float(brier_score_loss(y, p)), 4),
        "ece": round(ece_hesapla(y, p), 4),
    }


def aktarim_degerlendir(model, kaynak_oran: float, X_hedef, y_hedef, boot: int) -> dict:
    """Bir veri setinde eğitilmiş modeli diğer veri setinde değerlendirir; ham ve taban-oranı düzeltmeli kalibrasyon."""
    p = model.predict_proba(X_hedef)[:, 1]
    ham = metrikler(y_hedef, p, boot)
    hedef_oran = float(np.mean(y_hedef))
    p_dz = _kaydir_dizi(p, kaynak_oran, hedef_oran)
    ham["brier_taban_duzeltmeli"] = round(float(brier_score_loss(y_hedef, p_dz)), 4)
    ham["ece_taban_duzeltmeli"] = round(ece_hesapla(y_hedef, p_dz), 4)
    return ham


YAS_BANTLARI = [(18, 25), (26, 35), (36, 45), (46, 55), (56, 65), (66, 200)]
BERABERLIK_PUAN = 2.0  # önem payları bu puandan az farklıysa sıralama güvenilir sayılmaz


def yas_bandi_tablosu(X: pd.DataFrame, y) -> list[dict]:
    """Yaş bandına göre ham temerrüt oranı (diğer özellikleri kontrol etmez; yalnızca betimleyicidir)."""
    y = np.asarray(y)
    satirlar = []
    for alt, ust in YAS_BANTLARI:
        m = ((X["AGE"] >= alt) & (X["AGE"] <= ust)).to_numpy()
        satirlar.append({
            "bant": f"{alt}-{ust}" if ust < 200 else f"{alt}+",
            "n": int(m.sum()),
            "temerrut_orani": round(float(y[m].mean()), 4) if m.sum() else None,
        })
    return satirlar


def esit_ciftler(pay: dict, tol: float = BERABERLIK_PUAN) -> list[list[str]]:
    """Önem payı birbirine tol puandan yakın özellik çiftleri (sıralamaları ayırt edilemez)."""
    s = pd.Series(pay)[ORTAK].sort_values(ascending=False)
    cift = []
    for i in range(len(s)):
        for j in range(i + 1, len(s)):
            if s.iloc[i] - s.iloc[j] < tol:
                cift.append([s.index[i], s.index[j]])
    return cift


# --------------------------------------------------------------------------------------
# SHAP tutarlılığı
# --------------------------------------------------------------------------------------
def shap_onemi(model, X: pd.DataFrame, ornek: int = 400, arka: int = 100) -> dict:
    """Global SHAP önemi (ortalama |SHAP|, yüzde pay) ve etki yönü (özellik değeri ile SHAP arası Spearman)."""
    import shap

    f = lambda x: model.predict_proba(pd.DataFrame(x, columns=X.columns))[:, 1]
    arkaplan = X.sample(min(arka, len(X)), random_state=42)
    secilen = X.sample(min(ornek, len(X)), random_state=7)
    deger = pd.DataFrame(shap.Explainer(f, arkaplan)(secilen).values, columns=X.columns, index=secilen.index)

    mutlak = deger.abs().mean()
    pay = (mutlak / mutlak.sum() * 100).round(2)
    yon = {}
    for c in X.columns:
        if secilen[c].nunique() > 1 and deger[c].nunique() > 1:
            yon[c] = round(float(spearmanr(secilen[c], deger[c])[0]), 3)
        else:
            yon[c] = None
    return {"ort_mutlak_shap": mutlak.round(5).to_dict(), "pay_yuzde": pay.to_dict(), "yon_spearman": yon}


def shap_tutarliligi(uci: dict, gmsc: dict) -> dict:
    a = pd.Series(uci["pay_yuzde"])[ORTAK]
    b = pd.Series(gmsc["pay_yuzde"])[ORTAK]
    tau = kendalltau(a, b)[0]
    rho = spearmanr(a, b)[0]
    yon_uyumu = {}
    for c in ORTAK:
        u, g = uci["yon_spearman"][c], gmsc["yon_spearman"][c]
        yon_uyumu[c] = None if (u is None or g is None) else bool(np.sign(u) == np.sign(g))
    cu, cg = esit_ciftler(uci["pay_yuzde"]), esit_ciftler(gmsc["pay_yuzde"])
    return {
        "kendall_tau": None if np.isnan(tau) else round(float(tau), 3),
        "spearman_rho": None if np.isnan(rho) else round(float(rho), 3),
        "ayni_en_onemli_ozellik": bool(a.idxmax() == b.idxmax()),
        "ayni_en_az_onemli_ozellik": bool(a.idxmin() == b.idxmin()),
        "en_az_onemli_uci": str(a.idxmin()),
        "en_az_onemli_gmsc": str(b.idxmin()),
        "esit_ciftler_uci": cu,
        "esit_ciftler_gmsc": cg,
        "siralama_guvenilir": not (cu or cg),
        "yon_uyumu": yon_uyumu,
    }


def shap_grafigi(uci: dict, gmsc: dict, yol: str) -> None:
    siralama = sorted(ORTAK, key=lambda c: -(uci["pay_yuzde"][c] + gmsc["pay_yuzde"][c]))[::-1]
    y = np.arange(len(siralama))
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.barh(y + 0.19, [uci["pay_yuzde"][c] for c in siralama], height=0.36, label="UCI (Tayvan, 2005)", color="#1f77b4")
    ax.barh(y - 0.19, [gmsc["pay_yuzde"][c] for c in siralama], height=0.36, label="GMSC (ABD, 2011)", color="#ff7f0e")
    ax.set_yticks(y)
    ax.set_yticklabels([ADLAR[c] for c in siralama])
    ax.set_xlabel("Global SHAP önem payı (%)")
    ax.set_title("Özellik önemi iki veri setinde tutarlı mı?")
    ax.legend(frameon=False, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(yol, dpi=200)
    plt.close(fig)


# --------------------------------------------------------------------------------------
# Rapor
# --------------------------------------------------------------------------------------
def _satir(ad, egitim, degerlendirme, m, duzeltmeli=False):
    ga = f"{m['roc_auc']:.4f} [{m['roc_auc_ga'][0]:.4f}, {m['roc_auc_ga'][1]:.4f}]"
    dz = f"{m['brier_taban_duzeltmeli']:.4f} / {m['ece_taban_duzeltmeli']:.4f}" if duzeltmeli else "-"
    return (f"| {ad} | {egitim} | {degerlendirme} | {m['n']} | {m['temerrut_orani'] * 100:.1f}% | {ga} | "
            f"{m['pr_auc']:.4f} | {m['ks']:.4f} | {m['brier']:.4f} / {m['ece']:.4f} | {dz} |")


def _beraberlik_notu(uyum: dict) -> list[str]:
    """Önem payları birbirine çok yakın özellikler varsa sıralama uyumunun yanıltıcı olabileceğini söyler."""
    if uyum["siralama_guvenilir"]:
        return []
    parcalar = []
    for ad, cift in (("UCI", uyum["esit_ciftler_uci"]), ("GMSC", uyum["esit_ciftler_gmsc"])):
        if cift:
            metin = "; ".join(f"{ADLAR[a]} ≈ {ADLAR[b]}" for a, b in cift)
            parcalar.append(f"{ad}: {metin}")
    return [
        f"**Uyarı:** Aşağıdaki özelliklerin önem payları {BERABERLIK_PUAN:g} puandan az farklıdır, bu yüzden aralarındaki "
        "sıra anlamlı değildir ve yukarıdaki sıralama korelasyonları iyimser olabilir. " + " | ".join(parcalar) + ". "
        "Daha güvenilir ifade: hangi özelliklerin hangi grupta (yüksek/düşük önem) yer aldığı.",
        "",
    ]


def _yas_tablosu(sonuc: dict) -> list[str]:
    u, g = sonuc["yas_bantlari"]["uci"], sonuc["yas_bantlari"]["gmsc"]
    satirlar = [
        "## 4b. Yaş etkisi: ham temerrüt oranı",
        "",
        "| Yaş bandı | UCI n | UCI temerrüt | GMSC n | GMSC temerrüt |",
        "|---|---|---|---|---|",
    ]
    for a, b in zip(u, g):
        fmt = lambda v: "-" if v is None else f"{v * 100:.1f}%"
        satirlar.append(f"| {a['bant']} | {a['n']} | {fmt(a['temerrut_orani'])} | {b['n']} | {fmt(b['temerrut_orani'])} |")
    satirlar += [
        "",
        "Bu oranlar diğer özellikleri (gecikme, limit kullanımı) kontrol etmez; yalnızca SHAP'taki yaş yönünün ham veride "
        "görünüp görünmediğini kontrol etmek içindir. Küçük n'li bantlardaki oranlar dalgalı olabilir.",
        "",
    ]
    return satirlar


def rapor_yaz(sonuc: dict, yol: str) -> None:
    ic, tr, sh, uyum, kalite = sonuc["ic_performans"], sonuc["aktarim"], sonuc["shap"], sonuc["shap_tutarliligi"], sonuc["veri_kalitesi"]
    g = kalite["gmsc"]
    satirlar = [
        "# Dış Doğrulama: İkinci Veri Seti ile Karşılaştırma",
        "",
        f"Üretim tarihi: {sonuc['tarih']}. Üretimdeki model bu analizle değiştirilmemiştir. Kod: `src/dis_dogrulama.py`.",
        "",
        "## 1. Veri setleri ve ortak özellik eşlemesi",
        "",
        "| | UCI Default of Credit Card Clients | Give Me Some Credit (GMSC) |",
        "|---|---|---|",
        "| Kapsam | Tayvan, Nisan-Eylül 2005, kredi kartı | ABD, 2011 (Kaggle yarışması), bireysel kredi |",
        f"| Ham kayıt | {kalite['uci']['kayit']} | {g['ham_kayit']} |",
        f"| Temizlik sonrası kayıt | {kalite['uci']['kayit']} | {g['kalan_kayit']} |",
        f"| Temerrüt oranı | {kalite['uci']['temerrut_orani'] * 100:.2f}% | {g['temerrut_orani'] * 100:.2f}% |",
        "| Hedef tanımı | Bir sonraki ay temerrüt | 2 yıl içinde 90+ gün ciddi gecikme |",
        "",
        f"GMSC temizliği: gecikme sütunlarındaki 96/98 yer tutucu kodları nedeniyle {g['yer_tutucu_96_98_cikarilan']} satır, "
        f"yaşı 18'in altında olan {g['yas_18_alti_cikarilan']} satır, eksik değerli {g['eksik_deger_cikarilan']} satır çıkarıldı.",
        "",
        "| Ortak özellik | UCI tanımı | GMSC tanımı |",
        "|---|---|---|",
        "| limit_kullanim_orani | Ortalama fatura / limit (0-2) | Revolving utilization (0-2) |",
        "| gecikme_sayisi | Son 6 ayda gecikilen ay sayısı | Son 2 yılda 30-59, 60-89 ve 90+ gün gecikme sayılarının toplamı (en fazla 6) |",
        "| en_uzun_gecikme | En uzun gecikme (ay, en fazla 3) | 90+ gün: 3, 60-89 gün: 2, 30-59 gün: 1, yok: 0 |",
        "| AGE | Yaş | Yaş |",
        "",
        "`odeme_orani` ve `son_ay_gecikme` GMSC'de karşılığı olmadığı için ortak kümeye alınmadı.",
        "",
        "## 2. Veri seti içinde performans (aynı model yapısı, %80/%20 ayrım, ortak 4 özellik)",
        "",
        "| Senaryo | Eğitim | Değerlendirme | n | Temerrüt | ROC-AUC [%95 GA] | PR-AUC | KS | Brier / ECE | Taban oranı düzeltmeli Brier / ECE |",
        "|---|---|---|---|---|---|---|---|---|---|",
        _satir("İç", "UCI", "UCI test", ic["uci"]),
        _satir("İç", "GMSC", "GMSC test", ic["gmsc"]),
        "",
        "## 3. Aktarım: bir veri setinde eğitip diğerinde değerlendirme",
        "",
        "| Senaryo | Eğitim | Değerlendirme | n | Temerrüt | ROC-AUC [%95 GA] | PR-AUC | KS | Brier / ECE | Taban oranı düzeltmeli Brier / ECE |",
        "|---|---|---|---|---|---|---|---|---|---|",
        _satir("Aktarım", "UCI", "GMSC (tümü)", tr["uci_to_gmsc"], True),
        _satir("Aktarım", "GMSC", "UCI (tümü)", tr["gmsc_to_uci"], True),
        "",
        f"ROC-AUC kaybı (aktarım - iç): UCI→GMSC {tr['uci_to_gmsc']['roc_auc'] - ic['gmsc']['roc_auc']:+.4f}, "
        f"GMSC→UCI {tr['gmsc_to_uci']['roc_auc'] - ic['uci']['roc_auc']:+.4f}.",
        "",
        "Taban oranı düzeltmesi, hedef veri setinin gözlenen temerrüt oranı bilindiğinde logit kaydırmasıyla yapılır "
        "(üretimdeki Türkiye uyarlamasıyla aynı yöntem, `decision_support._kaydir_dizi`). Gerçek hayatta hedef oran bir varsayım "
        "olacağı için bu sütun bir üst sınırı gösterir.",
        "",
        "## 4. Açıklama tutarlılığı (SHAP)",
        "",
        "![SHAP karşılaştırması](dis_dogrulama_shap.png)",
        "",
        "| Özellik | UCI pay (%) | GMSC pay (%) | UCI yön (Spearman) | GMSC yön (Spearman) | Yön aynı mı |",
        "|---|---|---|---|---|---|",
    ]
    for c in ORTAK:
        yon = uyum["yon_uyumu"][c]
        yon_metin = "-" if yon is None else ("evet" if yon else "hayır")
        u, gg = sh["uci"]["yon_spearman"][c], sh["gmsc"]["yon_spearman"][c]
        satirlar.append(
            f"| {ADLAR[c]} | {sh['uci']['pay_yuzde'][c]:.1f} | {sh['gmsc']['pay_yuzde'][c]:.1f} | "
            f"{'-' if u is None else f'{u:+.2f}'} | {'-' if gg is None else f'{gg:+.2f}'} | {yon_metin} |"
        )
    satirlar += [
        "",
        f"Sıralama uyumu: Kendall τ = {uyum['kendall_tau']}, Spearman ρ = {uyum['spearman_rho']}; "
        f"en önemli özellik {'aynı' if uyum['ayni_en_onemli_ozellik'] else 'farklı'}, "
        f"en az önemli özellik {'aynı' if uyum['ayni_en_az_onemli_ozellik'] else 'farklı'} "
        f"(UCI: {ADLAR[uyum['en_az_onemli_uci']]}, GMSC: {ADLAR[uyum['en_az_onemli_gmsc']]}). "
        "Yalnızca 4 özellik karşılaştırıldığı için bu korelasyonlar kaba bir göstergedir (olası değerler çok az).",
        "",
        *_beraberlik_notu(uyum),
        "Yön sütunu, özellik değeri arttıkça SHAP katkısının artıp artmadığını gösterir (+ ise değer arttıkça risk artar).",
        "",
        *_yas_tablosu(sonuc),
        "## 5. Sınırlılıklar",
        "",
        "- İki veri seti farklı ülke, dönem, ürün ve hedef tanımına sahiptir; aktarım kaybı bu farkların bileşimidir, tek bir nedene bağlanamaz.",
        "- `gecikme_sayisi` UCI'da ay sayısı, GMSC'de olay sayısıdır ve pencere uzunlukları farklıdır (6 ay / 2 yıl). Eşleme yaklaşıktır.",
        "- Ortak küme yalnızca 4 özelliktir; üretimdeki 6 özellikli modelin sonuçlarıyla birebir karşılaştırılamaz.",
        "- Hedef oran farkı (UCI ve GMSC) nedeniyle Brier skorları veri setleri arasında doğrudan karşılaştırılmamalıdır; ROC-AUC ve düzeltmeli sütunlar daha uygundur.",
        "- Türkiye'ye ait birey bazlı açık bir veri seti bulunmadığı için bu analiz Türkiye'de doğruluk kanıtı değildir; yalnızca davranışsal ilişkinin iki bağımsız veri setinde tutarlı olup olmadığını sınar.",
    ]
    with open(yol, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")


# --------------------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--gmsc", default=GMSC_YOLU, help="GMSC cs-training.csv yolu")
    ap.add_argument("--ornek", type=int, default=400, help="SHAP için açıklanan örnek sayısı")
    ap.add_argument("--boot", type=int, default=200, help="ROC-AUC bootstrap sayısı")
    args = ap.parse_args()

    if not os.path.exists(args.gmsc):
        raise FileNotFoundError(
            f"GMSC dosyası bulunamadı: {args.gmsc}\n"
            "Kaggle'dan 'Give Me Some Credit' yarışmasının cs-training.csv dosyasını indirip "
            "data/raw/GiveMeSomeCredit/ altına koyun (https://www.kaggle.com/c/GiveMeSomeCredit/data). "
            "Kullanım koşullarını docs/veri_kaynaklari.md'ye işleyin."
        )

    uci_ham = pd.read_csv(ham_veri_yolu())
    X_u, y_u = uci_ortak_ozellikler(uci_ham), uci_ham[UCI_HEDEF].astype(int)
    X_g, y_g, gmsc_notlar = gmsc_hazirla(pd.read_csv(args.gmsc))
    print(f"UCI: {len(X_u)} kayıt | GMSC: {len(X_g)} kayıt (temizlik sonrası)")

    Xu_e, Xu_t, yu_e, yu_t = train_test_split(X_u, y_u, test_size=0.20, random_state=42, stratify=y_u)
    Xg_e, Xg_t, yg_e, yg_t = train_test_split(X_g, y_g, test_size=0.20, random_state=42, stratify=y_g)

    print("Modeller eğitiliyor (aynı yapı: kalibre Random Forest, isotonic)...")
    model_u = yeni_model("isotonic").fit(Xu_e, yu_e)
    model_g = yeni_model("isotonic").fit(Xg_e, yg_e)

    ic = {
        "uci": metrikler(yu_t, model_u.predict_proba(Xu_t)[:, 1], args.boot),
        "gmsc": metrikler(yg_t, model_g.predict_proba(Xg_t)[:, 1], args.boot),
    }
    aktarim = {
        "uci_to_gmsc": aktarim_degerlendir(model_u, float(yu_e.mean()), X_g, y_g, args.boot),
        "gmsc_to_uci": aktarim_degerlendir(model_g, float(yg_e.mean()), X_u, y_u, args.boot),
    }

    print("SHAP hesaplanıyor...")
    shap_u = shap_onemi(model_u, Xu_t, ornek=args.ornek)
    shap_g = shap_onemi(model_g, Xg_t, ornek=args.ornek)

    sonuc = {
        "tarih": date.today().isoformat(),
        "ozellikler": ORTAK,
        "veri_kalitesi": {
            "uci": {"kayit": int(len(X_u)), "temerrut_orani": round(float(y_u.mean()), 4)},
            "gmsc": gmsc_notlar,
        },
        "ic_performans": ic,
        "aktarim": aktarim,
        "shap": {"uci": shap_u, "gmsc": shap_g},
        "shap_tutarliligi": shap_tutarliligi(shap_u, shap_g),
        "yas_bantlari": {"uci": yas_bandi_tablosu(X_u, y_u), "gmsc": yas_bandi_tablosu(X_g, y_g)},
    }

    os.makedirs(RAPOR, exist_ok=True)
    with open(os.path.join(RAPOR, "dis_dogrulama.json"), "w", encoding="utf-8") as f:
        json.dump(sonuc, f, ensure_ascii=False, indent=2)
    shap_grafigi(shap_u, shap_g, os.path.join(RAPOR, "dis_dogrulama_shap.png"))
    rapor_yaz(sonuc, os.path.join(RAPOR, "dis_dogrulama.md"))
    print("Yazıldı: reports/dis_dogrulama.md, reports/dis_dogrulama.json, reports/dis_dogrulama_shap.png")


if __name__ == "__main__":
    main()
