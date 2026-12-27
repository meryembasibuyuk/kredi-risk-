"""Banka ön uygunluk ve maliyet karşılaştırması.

ÖNEMLİ SINIRLAR
- Bankaların gerçek onay kriterleri ve risk iştahı kamuya açık DEĞİLDİR; bu modül bir bankanın
  başvuruyu onaylayacağını söyleyemez. Yalnızca (1) ML modelinin temerrüt riskini, (2) bankaların
  yayımladığı kamuya açık şartları ve (3) taksit yükünü birleştiren bir ÖN DEĞERLENDİRME üretir.
- Model, kredi kartı temerrüdü verisiyle (UCI, Tayvan 2005) eğitilmiştir; ihtiyaç kredisi için sonuç yalnızca
  bir ön değerlendirmedir. "İhtimal" etiketi (Yüksek/Orta/Düşük) tüm bankalar için aynı model kararından gelir.
- Aynı kişi için ML riski bankadan bağımsızdır. Bankalar arasındaki fark, yayımlanan şartlardan
  (yaş, belge, azami vade, taksit/gelir sınırı) ve referans faiz oranından gelir.
- Referans faizler ikincil bir karşılaştırma sitesinden alınmıştır, tarihlidir ve günlük değişir.
  Oranların aylık olduğu varsayılmıştır (kaynakta ay/yıl belirtilmiyor). Taksitlere KKDF ve BSMV eklenir;
  masraf ve sigorta hesaba katılmamıştır.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import pandas as pd

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BANKA_YOLU = os.path.join(KOK, "data", "external", "banka_kriterleri.csv")
VADE_YOLU = os.path.join(KOK, "data", "external", "bddk_vade_kurallari.csv")
FINDEKS_YOLU = os.path.join(KOK, "data", "external", "findeks_bantlari.csv")

VARSAYILAN_MIN_YAS = 18
# Bireysel kredi faizine eklenen vergiler: %15 KKDF + %15 BSMV.
VERGI_CARPANI = 1.30
# Yalnızca Akbank bu sınırı yayımlıyor; diğer bankalar için referans değer olarak kullanılır (varsayım).
VARSAYILAN_TAKSIT_GELIR_ORANI = 0.50
KARAR_IHTIMAL_HARITASI = {
    "Onayla": "Yüksek",
    "Manuel İnceleme": "Orta",
    "Reddet": "Düşük",
}


def banka_yukle(yol: str = BANKA_YOLU) -> pd.DataFrame:
    return pd.read_csv(yol, encoding="utf-8")


def vade_kurallari_yukle(yol: str = VADE_YOLU) -> pd.DataFrame:
    return pd.read_csv(yol, encoding="utf-8")


def findeks_bandi(not_degeri: int | None, yol: str = FINDEKS_YOLU) -> str | None:
    if not_degeri is None or not_degeri < 0:
        return None
    bantlar = pd.read_csv(yol, encoding="utf-8")
    for _, b in bantlar.iterrows():
        if b["min_not"] <= not_degeri <= b["max_not"]:
            return b["bant"]
    return None


def azami_vade(tutar: float, vade_tablosu: pd.DataFrame) -> int:
    """Tutara göre yasal azami vade (ay). Sınırlar: 250000 dahil 36 ay, üstü 24 ay."""
    for _, r in vade_tablosu.sort_values("tutar_alt_tl").iterrows():
        ust = r["tutar_ust_tl"]
        if pd.isna(ust) or tutar <= ust:
            return int(r["azami_vade_ay"])
    return int(vade_tablosu["azami_vade_ay"].min())


def taksit_hesapla(tutar: float, aylik_faiz_yuzde: float, vade_ay: int) -> float:
    """Eşit taksitli (anüite) aylık taksit. Masraf ve vergiler dahil değildir."""
    if tutar < 0:
        raise ValueError("tutar negatif olamaz")
    if aylik_faiz_yuzde < 0:
        raise ValueError("aylık faiz oranı negatif olamaz")
    if vade_ay <= 0:
        raise ValueError("vade pozitif olmalı")
    r = aylik_faiz_yuzde / 100.0
    if r == 0:
        return tutar / vade_ay
    return tutar * r / (1 - (1 + r) ** (-vade_ay))


def tahmini_taksit(tutar: float, vade_ay: int) -> float:
    """Bankaların referans faizlerinin ortancasıyla (vergiler dahil) yaklaşık aylık taksit."""
    faiz = float(banka_yukle()["referans_faiz_yuzde"].median())
    return taksit_hesapla(tutar, faiz * VERGI_CARPANI, vade_ay)


def odeme_plani(tutar: float, aylik_faiz_yuzde: float, vade_ay: int,
                vergi_carpani: float = VERGI_CARPANI) -> pd.DataFrame:
    """Eşit taksitli kredinin ay ay dökümü; KKDF ve BSMV dahil, masraf ve sigorta hariç."""
    oran = aylik_faiz_yuzde * vergi_carpani
    taksit = taksit_hesapla(tutar, oran, vade_ay)
    kalan, satirlar = float(tutar), []
    for ay in range(1, vade_ay + 1):
        maliyet = kalan * oran / 100.0
        anapara = kalan if ay == vade_ay else taksit - maliyet
        kalan -= anapara
        faiz = maliyet / vergi_carpani
        satirlar.append({"Ay": ay, "Taksit (TL)": round(anapara + maliyet, 2), "Faiz (TL)": round(faiz, 2),
                         "Vergi (TL)": round(maliyet - faiz, 2), "Anapara (TL)": round(anapara, 2),
                         "Kalan borç (TL)": round(abs(kalan), 2)})
    return pd.DataFrame(satirlar)


def azami_tutar(taksit_siniri: float, aylik_faiz_yuzde: float, vade_ay: int, vade_tablosu: pd.DataFrame) -> float:
    """Taksit sınırını aşmadan ve yasal vade kuralına uyarak alınabilecek azami tutar."""
    if taksit_siniri <= 0:
        return 0.0
    r = aylik_faiz_yuzde / 100.0
    ham = taksit_siniri * vade_ay if r == 0 else taksit_siniri * (1 - (1 + r) ** (-vade_ay)) / r
    # Vade kuralı: istenen vade, tutarın izin verdiği azami vadeyi aşmamalı
    for _, k in vade_tablosu.sort_values("tutar_alt_tl", ascending=False).iterrows():
        if vade_ay <= k["azami_vade_ay"]:
            continue
        # bu kademede vade aşılıyor: tutar bu kademenin alt sınırını geçemez
        ham = min(ham, float(k["tutar_alt_tl"]))
    return max(0.0, ham)


@dataclass
class BankaSonucu:
    banka: str
    ihtimal: str                      # Yüksek / Orta / Düşük / Uygun değil
    taksit_tl: float | None
    toplam_geri_odeme_tl: float | None
    uygulanan_vade_ay: int
    azami_tutar_tl: float | None
    faiz_yuzde: float | None
    kaynak_durumu: str
    notlar: list[str] = field(default_factory=list)


def degerlendir(
    risk_olasiligi: float,
    karar: str,
    yas: int,
    aylik_gelir: float,
    istenen_tutar: float,
    vade_ay: int,
    mevcut_aylik_borc_odemesi: float = 0.0,
    gelir_belgesi_var: bool = True,
    findeks_notu: int | None = None,
    bankalar: pd.DataFrame | None = None,
    vade_tablosu: pd.DataFrame | None = None,
) -> list[BankaSonucu]:
    """Her banka için ön uygunluk sonucu üretir. `karar`: karar_destek.karar_ver çıktısı."""
    bankalar = banka_yukle() if bankalar is None else bankalar
    vade_tablosu = vade_kurallari_yukle() if vade_tablosu is None else vade_tablosu

    genel_faiz = bankalar["referans_faiz_yuzde"].dropna().median()
    yasal_vade = azami_vade(istenen_tutar, vade_tablosu)
    bant = findeks_bandi(findeks_notu, yol=FINDEKS_YOLU)
    temel_ihtimal = KARAR_IHTIMAL_HARITASI.get(karar, "Orta")
    sonuclar: list[BankaSonucu] = []

    for _, b in bankalar.iterrows():
        notlar: list[str] = []
        nedenler: list[str] = []

        if karar not in KARAR_IHTIMAL_HARITASI:
            notlar.append(f"Tanımsız karar etiketi ('{karar}') için 'Orta' baz ihtimal varsayıldı.")

        min_yas = VARSAYILAN_MIN_YAS if pd.isna(b["min_yas"]) else int(b["min_yas"])
        if pd.isna(b["min_yas"]):
            notlar.append("Bankanın yaş şartı kaynakta bulunamadı, 18 kabul edildi.")
        if yas < min_yas:
            nedenler.append(f"Yaş sınırı {min_yas}")

        gelir_gerekli = True if pd.isna(b["gelir_belgesi_gerekli"]) else bool(int(b["gelir_belgesi_gerekli"]))
        if gelir_gerekli and not gelir_belgesi_var:
            nedenler.append("Belgelenmiş gelir gerekli")

        banka_vade = yasal_vade if pd.isna(b["azami_vade_ay_banka"]) else min(yasal_vade, int(b["azami_vade_ay_banka"]))
        vade = min(vade_ay, banka_vade)
        if vade < vade_ay:
            notlar.append(f"İstenen vade {vade_ay} ay, bu tutarda azami {vade} ay uygulanır.")

        if pd.isna(b["referans_faiz_yuzde"]):
            faiz = float(genel_faiz)
            notlar.append("Bu banka için faiz bulunamadı; diğer bankaların ortancası kullanıldı.")
        else:
            faiz = float(b["referans_faiz_yuzde"])

        taksit = taksit_hesapla(istenen_tutar, faiz * VERGI_CARPANI, vade)
        toplam = taksit * vade

        oran = VARSAYILAN_TAKSIT_GELIR_ORANI if pd.isna(b["azami_taksit_gelir_orani"]) else float(b["azami_taksit_gelir_orani"])
        if pd.isna(b["azami_taksit_gelir_orani"]):
            notlar.append("Taksit/gelir sınırı bu banka için yayımlanmamış; %50 referans alındı (Akbank'ın yayımladığı değer).")

        if aylik_gelir <= 0:
            yuk = float("inf")
            notlar.append("Aylık net gelir 0 veya daha düşük girildiği için taksit/gelir oranı hesaplanamadı.")
        else:
            yuk = (mevcut_aylik_borc_odemesi + taksit) / aylik_gelir

        taksit_siniri = max(0.0, oran * aylik_gelir - mevcut_aylik_borc_odemesi)
        az_tutar = azami_tutar(taksit_siniri, faiz * VERGI_CARPANI, vade, vade_tablosu)

        if nedenler:
            ihtimal = "Uygun değil"
            notlar = [f"Şart sağlanmıyor: {n}" for n in nedenler] + notlar
        elif yuk > oran:
            ihtimal = "Düşük"
            if aylik_gelir > 0:
                notlar.append(f"Toplam taksit/gelir oranı %{yuk * 100:.0f}, sınır %{oran * 100:.0f}. Tutarı veya taksit yükünü azaltın.")
        else:
            ihtimal = temel_ihtimal
            if ihtimal == "Düşük":
                notlar.append("Model riski yüksek bulduğu için ihtimal düşük.")

        if bant in ("Kritik", "Gelişime Açık", "Gelisime Acik"):
            notlar.append(f"Findeks bandınız '{bant}' (yüksek risk grubu); bankalar notu ayrıca değerlendirir, ihtimal etkilenebilir.")
        if isinstance(b["ek_sartlar"], str) and b["ek_sartlar"]:
            notlar.append("Banka notu: " + b["ek_sartlar"])

        sonuclar.append(BankaSonucu(
            banka=b["banka"], ihtimal=ihtimal, taksit_tl=round(taksit, 2), toplam_geri_odeme_tl=round(toplam, 2),
            uygulanan_vade_ay=int(vade), azami_tutar_tl=round(az_tutar, 0), faiz_yuzde=faiz,
            kaynak_durumu=b["kaynak_durumu"], notlar=notlar))

    sira = {"Yüksek": 0, "Orta": 1, "Düşük": 2, "Uygun değil": 3}
    return sorted(sonuclar, key=lambda s: (sira[s.ihtimal], s.toplam_geri_odeme_tl or 0))


def kredi_secenekleri(vadeler=(3, 6, 12, 24, 36), **basvuru) -> pd.DataFrame:
    """Kredi sihirbazı: her vade için şartları sağlanan bankalar içindeki en yüksek azami tutar.

    `basvuru`: degerlendir() parametreleri (istenen_tutar ve vade_ay hariç). Azami tutar yalnızca
    taksit/gelir sınırı ve yasal vade kuralına dayanır; model "Reddet" diyorsa seçenek üretilmez.
    """
    if basvuru["karar"] == "Reddet":
        return pd.DataFrame()
    satirlar = []
    for vade in vadeler:
        # küçük bir tutarla sorulur ki yasal vade kısıtı istenen tutardan etkilenmesin
        sonuclar = [r for r in degerlendir(istenen_tutar=1000, vade_ay=vade, **basvuru)
                    if r.ihtimal != "Uygun değil" and r.uygulanan_vade_ay == vade]
        if not sonuclar:
            continue
        en_iyi = max(sonuclar, key=lambda r: (r.azami_tutar_tl, -r.faiz_yuzde))
        tutar = int(en_iyi.azami_tutar_tl // 100 * 100)
        if tutar < 1000:
            continue
        satirlar.append({"Vade (ay)": vade, "En fazla tutar (TL)": tutar, "Banka": en_iyi.banka,
                         "Aylık taksit (TL)": round(taksit_hesapla(tutar, en_iyi.faiz_yuzde * VERGI_CARPANI, vade)),
                         "Toplam geri ödeme (TL)": round(taksit_hesapla(tutar, en_iyi.faiz_yuzde * VERGI_CARPANI, vade) * vade)})
    return pd.DataFrame(satirlar)
