"""Güven katmanını test verisinde doğrular ve reports/guven_analizi.md + .png üretir.

Çalıştırma (proje kökünden):  python src/guven_analizi.py

Önkoşul: `python src/train.py` ile models/ altında model ve OOF olasılıkları hazır olmalı.
Test verisi yalnızca değerlendirmede kullanılır; konformal eşikler yalnızca eğitim OOF verisinden gelir.
"""
import os
import sys
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decision_support import (EGITIM_TEMERRUT_ORANI, KOK, MODEL_YOLU, bddk_takip_orani,  # noqa: E402
                              ham_veri_yolu, karar_ver, meta_yukle)
from features import kullanici_ozellikleri, oransal_ozellikler  # noqa: E402
from guven import ALFA_VARSAYILAN, GuvenKatmani, guvenli_karar, kantil  # noqa: E402

HEDEF = "default.payment.next.month"
RAPOR_MD = os.path.join(KOK, "reports", "guven_analizi.md")
RAPOR_PNG = os.path.join(KOK, "reports", "guven_analizi.png")


def _yuzde(x, n=1):
    return f"%{100 * x:.{n}f}".replace(".", ",")


def standart_konformal(p_oof, y_oof, p, alfa):
    """Karşılaştırma için sınıf koşullu OLMAYAN (tek eşikli) konformal küme."""
    skor = np.where(y_oof == 1, 1 - p_oof, p_oof)
    q = kantil(skor, alfa)
    return p <= q, (1 - p) <= q


def main():
    df = pd.read_csv(ham_veri_yolu())
    egitim, test = train_test_split(df, test_size=0.20, random_state=42, stratify=df[HEDEF])
    X_t, y_t = oransal_ozellikler(test), test[HEDEF].values
    model = joblib.load(MODEL_YOLU)
    p_t = model.predict_proba(X_t)[:, 1]
    meta = meta_yukle()
    esik_onay, esik_red = meta["esik_onay"], meta["esik_red"]

    gk = GuvenKatmani.egitimden_kur()
    oof = np.load(os.path.join(KOK, "models", "oof_olasiliklari.npz"))
    p_oof, y_oof = oof["p"].astype(float), oof["y"].astype(int)
    n_test = len(y_t)
    satirlar = []

    # ------------------------------------------------------------ 1) kapsama doğrulaması
    kapsama = []
    for alfa in (0.05, 0.10, 0.20):
        in0, in1 = gk.kume_maskeleri(p_t, alfa)
        boyut = in0.astype(int) + in1.astype(int)
        kapsama.append({
            "alfa": alfa, "hedef": 1 - alfa,
            "kapsam_sinif0": in0[y_t == 0].mean(), "kapsam_sinif1": in1[y_t == 1].mean(),
            "tek_0": ((boyut == 1) & in0).mean(), "tek_1": ((boyut == 1) & in1).mean(),
            "belirsiz": (boyut == 2).mean(), "bos": (boyut == 0).mean(),
            "oran_tek_0": y_t[(boyut == 1) & in0].mean(), "oran_tek_1": y_t[(boyut == 1) & in1].mean(),
            "oran_belirsiz": y_t[boyut == 2].mean(),
        })
    kap = pd.DataFrame(kapsama)

    # ------------------------------------------------------------ 2) Türkiye: sınıf payı kayması
    hedef_tr = bddk_takip_orani("kredi_karti")
    w = np.where(y_t == 1, hedef_tr / EGITIM_TEMERRUT_ORANI, (1 - hedef_tr) / (1 - EGITIM_TEMERRUT_ORANI))
    in0m, in1m = gk.kume_maskeleri(p_t, ALFA_VARSAYILAN)
    in0s, in1s = standart_konformal(p_oof, y_oof, p_t, ALFA_VARSAYILAN)

    def kapsam_ozeti(in0, in1):
        c0, c1 = in0[y_t == 0].mean(), in1[y_t == 1].mean()
        kapsam_i = np.where(y_t == 1, in1, in0)
        return c0, c1, kapsam_i.mean(), float((w * kapsam_i).sum() / w.sum())

    mond = kapsam_ozeti(in0m, in1m)
    stan = kapsam_ozeti(in0s, in1s)

    # ------------------------------------------------------------ 3) güven seviyeleri
    tablo = gk.toplu(X_t, p_t)
    tablo["y"] = y_t
    tablo["karar"] = [karar_ver(p, esik_onay, esik_red) for p in p_t]
    guven_ozet = tablo.groupby("guven").agg(musteri=("y", "size"), temerrut=("y", "mean"))
    guven_ozet["pay"] = guven_ozet["musteri"] / n_test
    guven_ozet = guven_ozet.reindex([s for s in ("Yüksek", "Orta", "Düşük") if s in guven_ozet.index])
    kume_ozet = tablo.groupby("kume").agg(musteri=("y", "size"), temerrut=("y", "mean"))
    kume_ozet["pay"] = kume_ozet["musteri"] / n_test
    kapsam_ozet = tablo["kapsam"].value_counts(normalize=True)

    # Onay bölgesindeki (Onayla) kararlar: güvenli kümede temerrüt oranı
    onay = tablo[tablo["karar"] == "Onayla"]
    onay_net = onay[onay["kume"] == "Net: temerrüt beklenmiyor"]
    onay_belirsiz = onay[onay["kume"] != "Net: temerrüt beklenmiyor"]

    # ------------------------------------------------------------ 4) benzer müşteri aralığı (p dilimleri)
    dilim = pd.qcut(p_t, 10, duplicates="drop")
    satir_dilim = []
    for ad, idx in pd.Series(np.arange(n_test)).groupby(dilim, observed=True):
        i = idx.values
        p_orta = float(np.median(p_t[i]))
        oran, alt, ust, _ = gk.benzer_aralik(p_orta)
        gercek = float(y_t[i].mean())
        satir_dilim.append((p_orta, oran, alt, ust, gercek, len(i), alt <= gercek <= ust))
    dilim_df = pd.DataFrame(satir_dilim, columns=["p_medyan", "oof_oran", "alt", "ust", "test_oran", "n", "icinde"])

    # ------------------------------------------------------------ 5) örnekler: Türkiye profilleri ve 18 yaş
    ornek = pd.read_csv(os.path.join(KOK, "data", "external", "ornek_profiller.csv"))
    ornek_satirlar = []
    for _, r in ornek.iterrows():
        x = kullanici_ozellikleri(r["toplam_kart_limiti_tl"], r["kart_borcu_tl"], r["aylik_odenen_tl"],
                                  r["son_6_ay_gecikme_sayisi"], r["en_uzun_gecikme_ay"],
                                  r["en_uzun_gecikme_ay"] if r["son_6_ay_gecikme_sayisi"] else 0, r["yas"])
        p = float(model.predict_proba(x)[0, 1])
        s = gk.degerlendir(x, p, hedef_oran=hedef_tr)
        karar = karar_ver(p, esik_onay, esik_red)
        yeni, _ = guvenli_karar(karar, s.guven_seviyesi)
        ornek_satirlar.append((r["profil"], int(r["yas"]), p, s.kume_etiketi, s.kapsam, s.guven_seviyesi, karar, yeni))
    x18 = kullanici_ozellikleri(30000, 5000, 5000, 0, 0, 0, 18)
    p18 = float(model.predict_proba(x18)[0, 1])
    s18 = gk.degerlendir(x18, p18, hedef_oran=hedef_tr)
    k18, _ = guvenli_karar(karar_ver(p18, esik_onay, esik_red), s18.guven_seviyesi)

    # ------------------------------------------------------------ rapor
    ml = []
    a = ml.append
    a("# Güven ve Belirsizlik Analizi\n")
    a("Bu rapor `python src/guven_analizi.py` ile üretilir. Konformal eşikler ve kapsam sınırları yalnızca "
      "**eğitim verisinden** (out-of-fold olasılıklar) gelir; aşağıdaki tüm sonuçlar **hiç görülmemiş 6.000 kişilik test verisinde** ölçülmüştür.\n")
    a("## 1. Yöntem (özet)\n")
    a("- **Konformal tahmin kümesi (sınıf koşullu):** her sınıf için ayrı eşik. Küme `{0}`, `{1}` veya `{0,1}` olur. "
      "Garanti: gerçek sınıf, her sınıf için ayrı ayrı en az 1-α olasılıkla kümede (değiş-tokuş edilebilirlik varsayımıyla).")
    a("- **Benzer müşterilerde gözlenen oran:** olasılığı en yakın 1000 eğitim müşterisinin gerçek temerrüt oranı ve Wilson %95 aralığı.")
    a("- **Kapsam kontrolü:** özellik aralıkları + Isolation Forest. Eğitim verisinde olmayan bölgeler (ör. 18-20 yaş) işaretlenir.\n")

    a("## 2. Kapsama gerçekten tutuyor mu? (test verisi)\n")
    a("| Hedef güven | Temerrüt etmeyenlerde kapsama | Temerrüt edenlerde kapsama | Net `{0}` | Net `{1}` | Belirsiz `{0,1}` |")
    a("|---|---|---|---|---|---|")
    for _, r in kap.iterrows():
        a(f"| %{100 * r['hedef']:.0f} | {_yuzde(r['kapsam_sinif0'])} | {_yuzde(r['kapsam_sinif1'])} | "
          f"{_yuzde(r['tek_0'])} | {_yuzde(r['tek_1'])} | {_yuzde(r['belirsiz'])} |")
    a("")
    r10 = kap[kap["alfa"] == 0.10].iloc[0]
    a(f"%90 güvende küme tek elemanlıysa gerçek temerrüt oranı: net `{{0}}` → {_yuzde(r10['oran_tek_0'])}, "
      f"net `{{1}}` → {_yuzde(r10['oran_tek_1'])}; model kararsızsa `{{0,1}}` → {_yuzde(r10['oran_belirsiz'])} "
      f"(test genelinde {_yuzde(y_t.mean())}).\n")

    a("## 3. Güven seviyeleri (%90 güven)\n")
    a("| Güven seviyesi | Kural | Müşteri payı |")
    a("|---|---|---|")
    kural = {"Yüksek": "Net tek sonuçlu küme ve profil eğitim kapsamında",
             "Orta": "Net küme ama sınırda profil, ya da model kararsız ama profil kapsamda",
             "Düşük": "Profil eğitim aralığı dışında, ya da hem kararsız hem sınırda"}
    for ad, r in guven_ozet.iterrows():
        a(f"| {ad} | {kural[ad]} | {_yuzde(r['pay'])} |")
    a("")
    a("Güven seviyesi riskin yüksek ya da düşük olduğunu değil, **modelin o başvuruda ne kadar emin olduğunu** gösterir; "
      "net `{1}` kümesi de 'yüksek güven' alabilir. Test verisi eğitimle aynı dağılımdan geldiği için 'Düşük' payı çok küçüktür; "
      "asıl işlevi Türkiye gibi farklı bir popülasyondan gelen profilleri yakalamaktır (bölüm 6).\n")
    a("| Tahmin kümesi | Müşteri payı | Gerçek temerrüt oranı | Küme tahmini doğru çıktı mı? |")
    a("|---|---|---|---|")
    dogru = {"Net: temerrüt beklenmiyor": 1 - kume_ozet.loc["Net: temerrüt beklenmiyor", "temerrut"] if "Net: temerrüt beklenmiyor" in kume_ozet.index else None,
             "Net: temerrüt bekleniyor": kume_ozet.loc["Net: temerrüt bekleniyor", "temerrut"] if "Net: temerrüt bekleniyor" in kume_ozet.index else None}
    for ad, r in kume_ozet.sort_values("temerrut").iterrows():
        d = dogru.get(ad)
        a(f"| {ad} | {_yuzde(r['pay'])} | {_yuzde(r['temerrut'])} | {_yuzde(d) if d is not None else 'tek tahmin yok'} |")
    a("")
    a(f"Kapsam kontrolü (test): " + ", ".join(f"{k} {_yuzde(v)}" for k, v in kapsam_ozet.items()) + ".\n")
    a(f"**Onayla** kararı verilen müşteriler içinde, küme de net `{{0}}` olanların temerrüt oranı "
      f"{_yuzde(onay_net['y'].mean())} ({len(onay_net)} kişi); küme belirsiz olanların oranı "
      f"{_yuzde(onay_belirsiz['y'].mean())} ({len(onay_belirsiz)} kişi). "
      "Yani aynı kararın içinde bile belirsizlik, riski ayırt eden ek bir bilgi taşır.\n")

    a("## 4. Türkiye senaryosu: neden sınıf koşullu konformal?\n")
    a(f"Türkiye'de temerrüt oranı (BDDK kart takip oranı) {_yuzde(hedef_tr, 2)}, Tayvan eğitim verisinde {_yuzde(EGITIM_TEMERRUT_ORANI)}. "
      "Test örneği Türkiye sınıf payına göre ağırlıklandırıldı (yalnızca sınıf payı değişir, p(x|y) aynı varsayılır).\n")
    a("| Yöntem (%90 hedef) | Temerrüt etmeyenlerde | Temerrüt edenlerde | Genel (Tayvan payı) | Genel (Türkiye payı) |")
    a("|---|---|---|---|---|")
    a(f"| Standart konformal (tek eşik) | {_yuzde(stan[0])} | {_yuzde(stan[1])} | {_yuzde(stan[2])} | {_yuzde(stan[3])} |")
    a(f"| **Sınıf koşullu (kullanılan)** | {_yuzde(mond[0])} | {_yuzde(mond[1])} | {_yuzde(mond[2])} | {_yuzde(mond[3])} |")
    a("")
    a("Standart yöntemde garanti yalnızca *genel* kapsama içindir; kritik hata olan temerrüt edeni kaçırma oranı sınıf payına "
      "bağlı kalır. Sınıf koşullu yöntemde temerrüt edenler için kapsama sınıf payından bağımsız olarak hedefe yakındır. "
      "Bu, **yalnızca sınıf payı kayması** için geçerlidir; özellik dağılımı da kayarsa (kovaryat kayması) garanti verilmez, "
      "bunun için kapsam kontrolü vardır.\n")

    a("## 5. Olasılık aralığı: benzer müşterilerde gözlenen oran\n")
    a("Her dilimin medyan olasılığı için eğitim (OOF) verisinden hesaplanan aralık ve test verisindeki gerçek oran:\n")
    a("| Medyan model olasılığı | Eğitimde benzer müşteri oranı | %95 aralık | Testte gerçek oran | Aralık içinde? |")
    a("|---|---|---|---|---|")
    for _, r in dilim_df.iterrows():
        a(f"| {_yuzde(r['p_medyan'])} | {_yuzde(r['oof_oran'])} | {_yuzde(r['alt'])} - {_yuzde(r['ust'])} | "
          f"{_yuzde(r['test_oran'])} | {'evet' if r['icinde'] else 'hayır'} |")
    a("")
    a(f"{int(dilim_df['icinde'].sum())}/{len(dilim_df)} dilimde test oranı aralığın içinde. Uç dilimlerde pencere asimetrik "
      "olabileceğinden aralık merkeze doğru kayabilir.\n")

    a("## 6. Türkiye örnek profilleri (sentetik) ve 18 yaş sınaması\n")
    a("| Profil | Yaş | Ham olasılık | Tahmin kümesi | Kapsam | Güven | Model kararı | Güvenli karar |")
    a("|---|---|---|---|---|---|---|---|")
    for pr, yas, p, kume, kap_d, gv, k1, k2 in ornek_satirlar:
        a(f"| {pr} | {yas} | {_yuzde(p)} | {kume} | {kap_d} | {gv} | {k1} | {k2} |")
    a(f"| *18 yaşında, düşük borçlu (sınama)* | 18 | {_yuzde(p18)} | {s18.kume_etiketi} | {s18.kapsam} | "
      f"{s18.guven_seviyesi} | {karar_ver(p18, esik_onay, esik_red)} | {k18} |")
    a("")
    if s18.kapsam_notlari:
        a("18 yaş uyarısı: " + s18.kapsam_notlari[0] + " Türkiye'de kredi kartı başvurusu 18 yaşından yapılabildiği için "
          "bu uyarı, modelin Tayvan verisinden gelen gerçek bir sınırlılığını gösterir.\n")

    a("## 7. Sınırlılıklar\n")
    a("- Konformal garanti **değiş-tokuş edilebilirlik** varsayar; test verisi eğitimle aynı kaynaktan (UCI, Tayvan 2005) geldiği için "
      "burada doğrulanabiliyor. Türkiye için aynı garantinin geçerli olduğu, **Türkiye verisi olmadan kanıtlanamaz**; "
      "yalnızca sınıf payı kayması durumunda korunduğu gösterildi.")
    a("- Eşikler, tam eğitim verisiyle eğitilen nihai modelden değil, 5 katlı OOF tahminlerinden kalibre edilir (standart çapraz konformal yaklaşımı). "
      "Test kapsamasının hedefe yakın çıkması bunun pratikte sorun yaratmadığını gösteriyor.")
    a("- Kapsama **ortalama** garantidir: her bir müşteri için ayrı ayrı garanti değildir.")
    a("- Kapsam kontrolü bir eşik tabanlı uyarıdır; modelin dışarıda ne kadar yanıldığını ölçmez.")
    a("- Bu katman modelin doğruluğunu artırmaz; doğruluğun nerede güvenilir olduğunu gösterir.\n")

    os.makedirs(os.path.dirname(RAPOR_MD), exist_ok=True)
    with open(RAPOR_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(ml))
    print("Yazıldı:", RAPOR_MD)

    grafik(kap, guven_ozet, kume_ozet)


def grafik(kap, guven_ozet, kume_ozet):
    """Poster için tek görsel: (sol) hedef-gerçek kapsama, (sağ) kümeye göre temerrüt oranı."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    mavi, turuncu, metin, ikincil, izgara = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": izgara, "text.color": metin})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4), dpi=200)

    # Sol: kapsama (nokta + hedef çizgisi)
    hedef = (kap["hedef"] * 100).values
    ax1.plot([75, 100], [75, 100], color=ikincil, lw=1, ls="--", zorder=1)
    ax1.plot(hedef, kap["kapsam_sinif0"] * 100, color=mavi, lw=2, marker="o", ms=8, mec="white", mew=2, zorder=3)
    ax1.plot(hedef, kap["kapsam_sinif1"] * 100, color=turuncu, lw=2, marker="o", ms=8, mec="white", mew=2, zorder=3)
    from matplotlib.lines import Line2D
    ax1.legend(handles=[Line2D([], [], color=mavi, lw=2, marker="o", ms=7, mec="white", label="Temerrüt etmeyenler"),
                        Line2D([], [], color=turuncu, lw=2, marker="o", ms=7, mec="white", label="Temerrüt edenler")],
               loc="lower right", frameon=False, fontsize=9)
    ax1.set_xlim(76, 100); ax1.set_ylim(76, 100)
    ax1.set_xlabel("Hedef güven (%)", color=ikincil); ax1.set_ylabel("Testte gerçekleşen kapsama (%)", color=ikincil)
    ax1.set_title("Garanti testte tutuyor", loc="left", fontsize=12, fontweight="bold")
    ax1.text(77, 98.3, "Kesikli çizgi: ideal (hedef = gerçekleşen)", color=ikincil, fontsize=8)

    # Sağ: kümeye göre temerrüt oranı
    sira = ["Net: temerrüt beklenmiyor", "Belirsiz: model iki sonuç arasında kararsız", "Net: temerrüt bekleniyor"]
    kisa = ["Net: beklenmiyor", "Belirsiz", "Net: bekleniyor"]
    sira = [s for s in sira if s in kume_ozet.index]
    vals = [kume_ozet.loc[s, "temerrut"] * 100 for s in sira]
    paylar = [kume_ozet.loc[s, "pay"] * 100 for s in sira]
    ad = [f"{kisa[['Net: temerrüt beklenmiyor', 'Belirsiz: model iki sonuç arasında kararsız', 'Net: temerrüt bekleniyor'].index(s)]}\n(müşterilerin %{pay:.0f}'i)"
          for s, pay in zip(sira, paylar)]
    bars = ax2.bar(ad, vals, color=mavi, width=0.55)
    for b, v, pay in zip(bars, vals, paylar):
        ax2.text(b.get_x() + b.get_width() / 2, v + 1.2, f"%{v:.0f}", ha="center", fontsize=11, fontweight="bold", color=metin)
    ax2.set_ylim(0, max(vals) * 1.2)
    ax2.set_ylabel("Gerçek temerrüt oranı (%)", color=ikincil)
    ax2.set_title("Küme, riski ayırt ediyor (%90 güven)", loc="left", fontsize=12, fontweight="bold")

    for ax in (ax1, ax2):
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(colors=ikincil, labelsize=9)
        ax.grid(axis="y", color=izgara, lw=0.8, zorder=0)
        ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(RAPOR_PNG, facecolor="white")
    print("Yazıldı:", RAPOR_PNG)


if __name__ == "__main__":
    main()
