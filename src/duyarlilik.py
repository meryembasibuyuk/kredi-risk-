"""Hedef temerrüt oranı varsayımının sonuca etkisi (duyarlılık analizi).

Çalıştırma (proje kökünden): python src/duyarlilik.py
Çıktılar: reports/duyarlilik_analizi.md, reports/duyarlilik_analizi.png

Eşik yalnızca eğitim verisinin out-of-fold tahminleriyle seçilir; bölge payları ve temerrüt oranları test kümesinde,
hedef popülasyonun sınıf payına göre ağırlıklandırılarak hesaplanır.
"""
import os

import joblib
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import analiz  # noqa: E402
from decision_support import (EGITIM_TEMERRUT_ORANI, KOK, MODEL_YOLU, OOF_YOLU, _kaydir_dizi,  # noqa: E402
                              bddk_takip_orani, hedef_orana_gore_esik, meta_yukle)
from features import oransal_ozellikler  # noqa: E402

ORANLAR = (0.03, 0.04, 0.05, 0.057, 0.0675, 0.08, 0.10, 0.12, 0.15)
BOLGELER = ("Onayla", "Manuel İnceleme", "Reddet")


def duyarlilik_tablosu(y_oof, p_oof, y_test, p_test, esik_red: float = 0.50, oranlar=ORANLAR,
                       kaynak: float = EGITIM_TEMERRUT_ORANI) -> pd.DataFrame:
    y_oof, y_test = np.asarray(y_oof), np.asarray(y_test)
    satirlar = []
    for h in oranlar:
        esik = hedef_orana_gore_esik(y_oof, p_oof, h, kaynak)
        p = _kaydir_dizi(p_test, kaynak, h)
        w = np.where(y_test == 1, h / kaynak, (1 - h) / (1 - kaynak))
        bolge = np.where(p < esik, "Onayla", np.where(p < esik_red, "Manuel İnceleme", "Reddet"))
        satir = {"Hedef oran (%)": round(h * 100, 2), "Onay eşiği": esik}
        for b in BOLGELER:
            m = bolge == b
            satir[f"{b} payı"] = float(w[m].sum() / w.sum())
            satir[f"{b} temerrüt"] = float((w[m] * y_test[m]).sum() / w[m].sum()) if w[m].sum() > 0 else np.nan
        satirlar.append(satir)
    return pd.DataFrame(satirlar)


def main():
    meta = meta_yukle()
    d = np.load(OOF_YOLU)
    test = analiz.test_verisi()
    p_test = joblib.load(MODEL_YOLU).predict_proba(oransal_ozellikler(test))[:, 1]
    t = duyarlilik_tablosu(d["y"], d["p"], test[analiz.HEDEF].to_numpy(), p_test, meta["esik_red"])

    kart, ihtiyac = bddk_takip_orani("kredi_karti") * 100, bddk_takip_orani("ihtiyac_kredisi") * 100
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.5))
    a1.plot(t["Hedef oran (%)"], t["Onay eşiği"], "o-", color="#2F6DB5")
    a1.set_xlabel("Hedef popülasyon temerrüt oranı (%)")
    a1.set_ylabel("Maliyet-optimal onay eşiği")
    a1.set_ylim(0, 0.30)
    a1.set_title("Onay eşiği hedef orana neredeyse duyarsız")
    for x, ad in ((kart, "Kredi kartı (BDDK)"), (ihtiyac, "İhtiyaç kredisi (BDDK)")):
        a1.axvline(x, ls="--", color="gray", lw=1)
        a1.text(x, 0.29, f" {ad}", rotation=90, va="top", fontsize=8)
    alt = np.zeros(len(t))
    for b, renk in zip(BOLGELER, ("#2E9E5B", "#E0A100", "#D64545")):
        a2.bar(t["Hedef oran (%)"].astype(str), t[f"{b} payı"] * 100, bottom=alt * 100, color=renk, label=b)
        alt += t[f"{b} payı"].to_numpy()
    a2.set_xlabel("Hedef popülasyon temerrüt oranı (%)")
    a2.set_ylabel("Müşteri payı (%)")
    a2.set_title("Karar bölgelerinin payı")
    a2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, fontsize=8, frameon=False)
    plt.tight_layout()
    fig.savefig(os.path.join(KOK, "reports", "duyarlilik_analizi.png"), dpi=150)
    plt.close(fig)

    g = t.copy()
    for c in g.columns:
        if "payı" in c or "temerrüt" in c:
            g[c] = (g[c] * 100).round(1).astype(str) + "%"
    satirlar = [list(g.columns), ["---"] * len(g.columns), *g.values.tolist()]
    metin = ("# Duyarlılık Analizi: Hedef Temerrüt Oranı\n\n"
             "Hedef oran bilinmediğinde sonucun ne kadar değiştiğini gösterir. Eşik eğitim verisinin out-of-fold tahminlerinde, "
             "bölge payları ve temerrüt oranları test kümesinde hedef orana göre ağırlıklandırılarak hesaplanır.\n\n"
             + "".join("| " + " | ".join(map(str, r)) + " |\n" for r in satirlar)
             + f"\nBDDK referansları: kredi kartı %{kart:.2f}, ihtiyaç kredisi %{ihtiyac:.2f}.\n\n"
             "Okuma notları: (1) Onay eşiği hedef orandan neredeyse bağımsızdır (0.16-0.19); çünkü olasılık ve sınıf ağırlıkları birlikte "
             "kayar ve kalibre olasılıkta 5:1 maliyetle teorik eşik 1/6'dır. (2) Hedef oran asıl olarak bölge paylarını değiştirir: oran arttıkça "
             "Manuel İnceleme ve Reddet bölgeleri büyür. (3) Düşük oranlarda Reddet bölgesi çok az kişi içerdiği için o bölgenin "
             "temerrüt oranı gürültülüdür (örneğin %3'te %100) ve yorumlanmamalıdır.\n")
    with open(os.path.join(KOK, "reports", "duyarlilik_analizi.md"), "w", encoding="utf-8") as f:
        f.write(metin)
    print(metin)


if __name__ == "__main__":
    main()
