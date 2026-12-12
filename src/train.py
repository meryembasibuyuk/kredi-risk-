"""Modeli oransal ozelliklerle egitir, kalibrasyonu ve esikleri belirler, kaydeder.

Calistirma (proje kokunden):  python src/train.py

Adimlar
1. Veri %80 egitim / %20 test ayrilir (random_state=42, stratify) - onceki notebooklarla ayni.
2. Egitim verisinde 5 katli capraz dogrulama (out-of-fold) ile kalibrasyon yontemi (sigmoid vs isotonic)
   ve maliyet-optimal onay esigi secilir.
3. Nihai model tum egitim verisiyle egitilir; test verisi yalnizca bir kez, en sonda kullanilir.

Karar bolgeleri (kalibre temerrut olasiligi p icin):
- Onayla          : p < esik_onay (maliyet-optimal esik: yanlis onay maliyeti 5, yanlis ret maliyeti 1)
- Manuel İnceleme : esik_onay <= p < esik_red
- Reddet          : p >= esik_red (0.50: temerrut, temerrutsuzluktan daha olasi)
"""
import json
import os
import sys
import warnings
from datetime import date

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             precision_score, recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decision_support import (EGITIM_TEMERRUT_ORANI, META_YOLU, MODEL_YOLU, OOF_YOLU, _kaydir_dizi,  # noqa: E402
                              bddk_takip_orani, ham_veri_yolu, hedef_orana_gore_esik, karar_ver)  # noqa: E402
from features import OZELLIK_SIRASI, oransal_ozellikler  # noqa: E402

HEDEF = "default.payment.next.month"
YANLIS_ONAY_MALIYETI = 5   # temerrut eden musteriye kredi vermek
YANLIS_RET_MALIYETI = 1    # temerrut etmeyecek musteriyi reddetmek
ESIK_RED = 0.50


def maliyet_optimal_esik(y, p, ust_sinir: float = ESIK_RED) -> float:
    adaylar = np.round(np.arange(0.05, ust_sinir, 0.01), 2)
    maliyet = []
    for e in adaylar:
        tahmin = (p >= e).astype(int)
        fn = int(((tahmin == 0) & (y == 1)).sum())
        fp = int(((tahmin == 1) & (y == 0)).sum())
        maliyet.append(fn * YANLIS_ONAY_MALIYETI + fp * YANLIS_RET_MALIYETI)
    return float(adaylar[int(np.argmin(maliyet))])


def temel_siniflandirici():
    return RandomForestClassifier(
        n_estimators=200,
        max_depth=6,
        min_samples_leaf=50,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )


def yeni_model(kalibrasyon_yontemi: str = "sigmoid"):
    return CalibratedClassifierCV(temel_siniflandirici(), method=kalibrasyon_yontemi, cv=3)


def en_iyi_kalibrasyonu_sec(X_egitim, y_egitim, cv):
    """Out-of-fold Brier skoruna gore en iyi kalibrasyon yontemini ve OOF olasiliklarini dondurur."""
    aday_sonuclari = {}
    for yontem in ("sigmoid", "isotonic"):
        p_oof = cross_val_predict(yeni_model(yontem), X_egitim, y_egitim, cv=cv, method="predict_proba")[:, 1]
        aday_sonuclari[yontem] = {
            "brier": float(brier_score_loss(y_egitim, p_oof)),
            "p_oof": p_oof,
        }
    secilen = min(aday_sonuclari, key=lambda k: aday_sonuclari[k]["brier"])
    return secilen, aday_sonuclari[secilen]["p_oof"], {
        k: round(v["brier"], 4) for k, v in aday_sonuclari.items()
    }


def main():
    df = pd.read_csv(ham_veri_yolu())
    egitim, test = train_test_split(df, test_size=0.20, random_state=42, stratify=df[HEDEF])
    X_egitim, y_egitim = oransal_ozellikler(egitim), egitim[HEDEF]
    X_test, y_test = oransal_ozellikler(test), test[HEDEF]

    # 1) Kalibrasyon yontemi ve esikler: yalnizca egitim verisinin OOF olasiliklariyla
    cv = StratifiedKFold(5, shuffle=True, random_state=42)
    kalibrasyon_yontemi, p_oof, oof_brier_karsilastirma = en_iyi_kalibrasyonu_sec(X_egitim, y_egitim, cv)
    esik_onay = maliyet_optimal_esik(y_egitim.values, p_oof, ust_sinir=ESIK_RED)

    # 1b) Türkiye senaryosu: hedef oran = BDDK kredi kartı takip oranı; eşik yine yalnızca eğitim verisiyle seçilir
    hedef_tr = bddk_takip_orani("kredi_karti")
    esik_onay_tr = hedef_orana_gore_esik(y_egitim.values, p_oof, hedef_tr)
    os.makedirs(os.path.dirname(OOF_YOLU), exist_ok=True)
    np.savez_compressed(OOF_YOLU, y=y_egitim.values.astype("int8"), p=p_oof.astype("float32"))

    # 2) Nihai model: tum egitim verisiyle
    model = yeni_model(kalibrasyon_yontemi).fit(X_egitim, y_egitim)

    # 3) Test degerlendirmesi (bir kez)
    p_test = model.predict_proba(X_test)[:, 1]
    fpr, tpr, _ = roc_curve(y_test, p_test)
    ikili = (p_test >= esik_onay).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, ikili).ravel()

    kararlar = pd.Series([karar_ver(p, esik_onay, ESIK_RED) for p in p_test])
    bolge = pd.DataFrame({"karar": kararlar, "y": y_test.values}).groupby("karar")["y"].agg(
        musteri="count", temerrut_orani="mean")
    bolge["pay"] = bolge["musteri"] / len(y_test)

    metrikler = {
        "roc_auc": round(float(roc_auc_score(y_test, p_test)), 4),
        "pr_auc": round(float(average_precision_score(y_test, p_test)), 4),
        "ks": round(float((tpr - fpr).max()), 4),
        "gini": round(float(2 * roc_auc_score(y_test, p_test) - 1), 4),
        "brier": round(float(brier_score_loss(y_test, p_test)), 4),
        f"precision_esik_{esik_onay}": round(float(precision_score(y_test, ikili)), 4),
        f"recall_esik_{esik_onay}": round(float(recall_score(y_test, ikili)), 4),
        "yanlis_onay_fn": int(fn),
        "yanlis_ret_fp": int(fp),
    }
    bolgeler = {
        k: {"pay": round(float(v.pay), 3), "temerrut_orani": round(float(v.temerrut_orani), 3)}
        for k, v in bolge.iterrows()
    }

    # Türkiye senaryosu test özeti: sınıf payları hedef orana göre ağırlıklandırılır
    p_tr = _kaydir_dizi(p_test, EGITIM_TEMERRUT_ORANI, hedef_tr)
    w_tr = np.where(y_test.values == 1, hedef_tr / EGITIM_TEMERRUT_ORANI, (1 - hedef_tr) / (1 - EGITIM_TEMERRUT_ORANI))
    kararlar_tr = np.array([karar_ver(p, esik_onay_tr, ESIK_RED) for p in p_tr])
    bolgeler_tr = {}
    for k in ("Onayla", "Manuel İnceleme", "Reddet"):
        m = kararlar_tr == k
        bolgeler_tr[k] = {"pay": round(float(w_tr[m].sum() / w_tr.sum()), 3),
                          "temerrut_orani": round(float((w_tr[m] * y_test.values[m]).sum() / max(w_tr[m].sum(), 1e-9)), 3)}

    meta = {
        "model": f"CalibratedClassifierCV(RandomForest, {kalibrasyon_yontemi}, cv=3)",
        "kalibrasyon_yontemi": kalibrasyon_yontemi,
        "oof_kalibrasyon_brier": oof_brier_karsilastirma,
        "ozellikler": OZELLIK_SIRASI,
        "esik_onay": esik_onay,
        "esik_red": ESIK_RED,
        "maliyetler": {"yanlis_onay": YANLIS_ONAY_MALIYETI, "yanlis_ret": YANLIS_RET_MALIYETI},
        "turkiye": {
            "hedef_temerrut_orani": round(hedef_tr, 4),
            "hedef_kaynagi": "BDDK kredi kartı takip oranı (data/external/bddk_takip_oranlari.csv)",
            "esik_onay": esik_onay_tr,
            "esik_red": ESIK_RED,
            "yontem": "Olasılıklar logit kaydırmasıyla hedef orana uyarlanır; eşik, önem ağırlıklı maliyetle eğitim OOF verisinde seçilir",
            "test_karar_bolgeleri_agirlikli": bolgeler_tr,
        },
        "esik_secimi": "Egitim verisinde 5 katli capraz dogrulama (out-of-fold) olasiliklariyla",
        "test_metrikleri": metrikler,
        "test_karar_bolgeleri": bolgeler,
        "veri": "UCI Default of Credit Card Clients (Yeh, 2009), CC BY 4.0, Tayvan 2005",
        "egitim_tarihi": date.today().isoformat(),
        "sklearn_surumu": sklearn.__version__,
    }

    os.makedirs(os.path.dirname(MODEL_YOLU), exist_ok=True)
    joblib.dump(model, MODEL_YOLU, compress=3)
    with open(META_YOLU, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(json.dumps({
        "kalibrasyon_yontemi": kalibrasyon_yontemi,
        "esik_onay": esik_onay,
        "esik_red": ESIK_RED,
        **metrikler,
    }, indent=2))
    print(bolge.round(3))
    print("Kaydedildi:", MODEL_YOLU)


if __name__ == "__main__":
    main()
