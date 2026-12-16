"""Eğitim verisinde 5 katlı çapraz doğrulama ile model ve kalibrasyon karşılaştırması.

Çalıştırma (proje kökünden): python src/model_karsilastirma.py
"""
import os
import sys

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decision_support import KOK  # noqa: E402
from features import oransal_ozellikler  # noqa: E402


BOOTSTRAP_SAYISI = 500


def guven_araliklari(y, tahminler: dict, n: int = BOOTSTRAP_SAYISI, seed: int = 42):
    """Aynı yeniden örneklemeleri tüm modellerde kullanarak %95 güven aralıkları ve AUC farkları üretir."""
    rng = np.random.default_rng(seed)
    idx = [rng.integers(0, len(y), len(y)) for _ in range(n)]
    sonuc = {ad: {"roc": [], "pr": [], "brier": []} for ad in tahminler}
    for i in idx:
        yi = y[i]
        if yi.min() == yi.max():
            continue
        for ad, p in tahminler.items():
            sonuc[ad]["roc"].append(roc_auc_score(yi, p[i]))
            sonuc[ad]["pr"].append(average_precision_score(yi, p[i]))
            sonuc[ad]["brier"].append(brier_score_loss(yi, p[i]))

    def aralik(v):
        lo, hi = np.percentile(v, [2.5, 97.5])
        return f"{np.mean(v):.4f} [{lo:.4f}, {hi:.4f}]"

    ga = ["| Model | ROC-AUC | PR-AUC | Brier |", "|---|---|---|---|"]
    for ad, r in sonuc.items():
        ga.append(f"| {ad} | {aralik(r['roc'])} | {aralik(r['pr'])} | {aralik(r['brier'])} |")

    fark = ["| Karşılaştırma (A - B) | ROC-AUC farkı [%95 GA] | Fark 0'dan ayırt edilebilir mi? |", "|---|---|---|"]
    adlar = list(tahminler)
    for a in adlar:
        for b in adlar:
            if adlar.index(a) >= adlar.index(b):
                continue
            d = np.array(sonuc[a]["roc"]) - np.array(sonuc[b]["roc"])
            lo, hi = np.percentile(d, [2.5, 97.5])
            ayirt = "evet" if lo > 0 or hi < 0 else "hayır"
            fark.append(f"| {a} - {b} | {d.mean():+.4f} [{lo:+.4f}, {hi:+.4f}] | {ayirt} |")
    return ga, fark


def main():
    df = pd.read_csv(os.path.join(KOK, "data", "raw", "UCI_Credit_Card.csv"))
    hedef = "default.payment.next.month"
    egitim = train_test_split(df, test_size=0.2, random_state=42, stratify=df[hedef])[0]
    X, y = oransal_ozellikler(egitim), egitim[hedef]

    rf_dengeli = RandomForestClassifier(
        n_estimators=200,
        max_depth=6,
        min_samples_leaf=50,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    modeller = {
        "Lojistik Regresyon": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        "Random Forest (ham)": RandomForestClassifier(
            n_estimators=200, max_depth=6, min_samples_leaf=50, random_state=42, n_jobs=-1
        ),
        "Random Forest (balanced, sigmoid kalibre)": CalibratedClassifierCV(
            rf_dengeli, method="sigmoid", cv=3
        ),
    }
    try:
        from xgboost import XGBClassifier
        modeller["XGBoost (ham)"] = XGBClassifier(
            n_estimators=200, max_depth=3, learning_rate=0.05, random_state=42, eval_metric="logloss"
        )
    except ImportError:
        print("xgboost kurulu değil, atlandı.")

    cv = StratifiedKFold(5, shuffle=True, random_state=42)
    satirlar = ["| Model | ROC-AUC | PR-AUC | KS | Gini | Brier |", "|---|---|---|---|---|---|"]
    tahminler = {}
    for ad, m in modeller.items():
        p = cross_val_predict(m, X, y, cv=cv, method="predict_proba")[:, 1]
        tahminler[ad] = p
        fpr, tpr, _ = roc_curve(y, p)
        roc = roc_auc_score(y, p)
        satirlar.append(
            f"| {ad} | {roc:.4f} | {average_precision_score(y, p):.4f} | "
            f"{(tpr - fpr).max():.4f} | {2 * roc - 1:.4f} | {brier_score_loss(y, p):.4f} |"
        )

    ga_satirlari, fark_satirlari = guven_araliklari(y.to_numpy(), tahminler)

    rapor_yolu = os.path.join(KOK, "reports", "model_karsilastirma.md")
    os.makedirs(os.path.dirname(rapor_yolu), exist_ok=True)
    metin = (
        "# Model Karşılaştırması (Eğitim verisi, 5 katlı CV)\n\n"
        + "\n".join(satirlar)
        + "\n\n> Not: Brier skoru düşük olan model olasılık kalibrasyonu açısından daha tutarlıdır.\n"
        + f"\n## %95 Güven Aralıkları (bootstrap, {BOOTSTRAP_SAYISI} yeniden örnekleme)\n\n"
        + "\n".join(ga_satirlari)
        + "\n\n## Modeller Arası ROC-AUC Farkı (eşleştirilmiş bootstrap)\n\n"
        + "\n".join(fark_satirlari)
        + "\n\n> Yorum: Aralık 0'ı içeriyorsa iki model arasındaki fark istatistiksel olarak ayırt edilemez."
        " Bu nedenle model seçimi yalnızca AUC'ye değil, kalibrasyona ve yorumlanabilirliğe de dayanır.\n"
    )
    with open(rapor_yolu, "w", encoding="utf-8") as f:
        f.write(metin)
    print(metin)


if __name__ == "__main__":
    main()
