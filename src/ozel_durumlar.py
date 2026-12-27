"""Özel durumlar katmanı: model çıktısının yanına açıklanabilir, kural tabanlı istisnalar ekler.

Model yalnızca 6 oransal özellik görür; gecikmenin *tutarını* bilmez. "Unutulan küçük borç" gibi
durumlar bu yüzden modelin dışında, şeffaf kurallarla ele alınır. Kurallar karar önerisini en fazla
bir kademe değiştirir (ör. Reddet -> Manuel İnceleme, Manuel İnceleme -> Onayla, Onayla -> Manuel İnceleme);
iki kademe atlamaz ve nihai karar her zaman açıklamasıyla birlikte gösterilir. Eşikler `OzelDurumAyarlari` içinde tek yerde durur ve sunumda gerekçelendirilebilir.
"""
from __future__ import annotations

from dataclasses import dataclass, field

SIRA = ["Onayla", "Manuel İnceleme", "Reddet"]


@dataclass(frozen=True)
class OzelDurumAyarlari:
    kucuk_borc_mutlak_tl: float = 500.0      # bu tutarın altındaki gecikmiş borç "küçük" sayılır
    kucuk_borc_limit_orani: float = 0.01     # ya da kart limitinin %1'i (hangisi büyükse)
    duzenli_odeme_orani: float = 0.80        # unutulan borç dışında ödeme oranı en az bu kadar olmalı
    unutulan_en_fazla_ay: int = 3            # unutulan borç için en fazla kaç ay gecikme sayısı
    unutulan_en_uzun_ay: int = 2             # ve ardışık en uzun gecikme (3+ ay = ağır gecikme kuralı)
    agir_gecikme_ay: int = 3                 # 90+ gün: otomatik onay verilmez
    tam_odeyen_orani: float = 0.95           # ekstreyi (neredeyse) tam ödeyen
    azami_borc_gelir_orani: float = 0.50     # mevcut taksit / net gelir bunu aşarsa otomatik onay yok


@dataclass
class OzelDurum:
    kod: str
    ad: str
    aciklama: str
    etki: str  # "yumusat" | "sertlestir" | "bilgi"


@dataclass
class OzelDurumSonucu:
    durumlar: list[OzelDurum] = field(default_factory=list)
    model_karari: str = ""
    nihai_karar: str = ""

    @property
    def degisti(self) -> bool:
        return self.model_karari != self.nihai_karar


def _tl(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".") + " TL"


def kucuk_borc_mu(gecikmis_borc_tl: float, kart_limiti: float, ayar: OzelDurumAyarlari = OzelDurumAyarlari()) -> bool:
    if gecikmis_borc_tl <= 0:
        return False
    sinir = max(ayar.kucuk_borc_mutlak_tl, ayar.kucuk_borc_limit_orani * max(kart_limiti, 0.0))
    return gecikmis_borc_tl <= sinir


def durumlari_bul(
    *,
    karar: str,
    gecikme_sayisi: int,
    en_uzun_gecikme: int,
    odeme_orani: float,
    limit_kullanim_orani: float,
    kart_limiti: float,
    gecikmis_borc_tl: float = 0.0,
    mevcut_aylik_taksit_tl: float = 0.0,
    aylik_gelir_tl: float = 0.0,
    istenen_taksit_tl: float = 0.0,
    ayar: OzelDurumAyarlari = OzelDurumAyarlari(),
) -> OzelDurumSonucu:
    """Girdiye uyan özel durumları bulur ve karar önerisine en fazla bir kademe etki eder."""
    durumlar: list[OzelDurum] = []
    nihai = karar

    # 1) Unutulan küçük borç: tek seferlik, tutarı küçük, geri kalan ödemeler düzenli.
    if (kucuk_borc_mu(gecikmis_borc_tl, kart_limiti, ayar) and gecikme_sayisi <= ayar.unutulan_en_fazla_ay and en_uzun_gecikme <= ayar.unutulan_en_uzun_ay
            and odeme_orani >= ayar.duzenli_odeme_orani):
        durumlar.append(OzelDurum(
            "unutulan_kucuk_borc", "Unutulan küçük borç",
            f"Gecikmiş borç yalnızca {_tl(gecikmis_borc_tl)}, gecikme kısa ve diğer ödemeler düzenli "
            f"(ödeme oranı %{odeme_orani * 100:.0f}). Model gecikmenin tutarını görmediği için bu durumu "
            "gerçekte olduğundan riskli sayabilir; bu yüzden karar bir kademe yumuşatılır "
            "(koşul: gecikmiş borç hemen kapatılmalı).",
            "yumusat"))
        if karar == "Reddet":
            nihai = "Manuel İnceleme"
        elif karar == "Manuel İnceleme":
            nihai = "Onayla"

    # 2) Ağır gecikme: 90+ gün geçmişi varsa model düşük risk dese bile otomatik onay verilmez.
    if en_uzun_gecikme >= ayar.agir_gecikme_ay:
        durumlar.append(OzelDurum(
            "agir_gecikme", "Ağır gecikme geçmişi",
            f"En uzun gecikme {en_uzun_gecikme} ay (90+ gün). Politika kuralı: bu geçmişle otomatik onay verilmez, "
            "başvuru uzman tarafından incelenir.",
            "sertlestir"))
        if karar == "Onayla":
            nihai = "Manuel İnceleme"

    # Borç yükü: model geliri hiç görmez; mevcut taksitler gelire göre yüksekse otomatik onay verilmez.
    if mevcut_aylik_taksit_tl > 0 and mevcut_aylik_taksit_tl > ayar.azami_borc_gelir_orani * max(aylik_gelir_tl, 0.0):
        durumlar.append(OzelDurum(
            "yuksek_borc_yuku", "Borç yükü yüksek",
            f"Mevcut aylık taksit ödemeleriniz ({_tl(mevcut_aylik_taksit_tl)}) aylık net gelirinizin "
            f"({_tl(aylik_gelir_tl)}) %{ayar.azami_borc_gelir_orani * 100:.0f}'sinden fazla. Model geliri görmediği için "
            "bu kural uygulanır: otomatik onay verilmez, başvuru uzman tarafından incelenir.",
            "sertlestir"))
        if nihai == "Onayla":
            nihai = "Manuel İnceleme"

    # İstenen kredi: model istenen tutarı da görmez; yeni taksit gelire sığmıyorsa otomatik onay verilmez.
    elif istenen_taksit_tl > 0 and (mevcut_aylik_taksit_tl + istenen_taksit_tl
                                    > ayar.azami_borc_gelir_orani * max(aylik_gelir_tl, 0.0)):
        durumlar.append(OzelDurum(
            "istenen_taksit_yuksek", "İstenen kredi gelire göre yüksek",
            f"İstediğiniz kredinin tahmini aylık taksiti ({_tl(istenen_taksit_tl)}) mevcut taksitlerinizle birlikte "
            f"aylık net gelirinizin ({_tl(aylik_gelir_tl)}) %{ayar.azami_borc_gelir_orani * 100:.0f}'sinden fazla. "
            "Model istenen tutarı görmediği için bu kural uygulanır: otomatik onay verilmez. Tutarı azaltmayı ya da "
            "vadeyi uzatmayı deneyin.",
            "sertlestir"))
        if nihai == "Onayla":
            nihai = "Manuel İnceleme"

    # 3) Limiti çok kullanan ama ekstreyi tam ödeyen kişi: model limit kullanımını riskli sayar.
    if (gecikme_sayisi == 0 and odeme_orani >= ayar.tam_odeyen_orani and limit_kullanim_orani >= 0.80):
        durumlar.append(OzelDurum(
            "yuksek_kullanim_tam_odeme", "Limiti çok kullanan ama borcu tam ödeyen",
            f"Limit kullanımı %{limit_kullanim_orani * 100:.0f} ama ekstre düzenli ve tam ödeniyor, hiç gecikme yok. "
            "Bu kişi harcamayı kartla yapıp ay sonunda kapatıyor olabilir; limit kullanımı yüksek olsa da risk "
            "gecikmesi olan birine göre düşüktür. Karar değiştirilmez, yalnızca not düşülür.",
            "bilgi"))

    return OzelDurumSonucu(durumlar=durumlar, model_karari=karar, nihai_karar=nihai)


def borc_kapaninca_girdi(girdi):
    """'Unutulan borç ödenirse' senaryosu: gecikme özellikleri sıfırlanır, geri kalanı aynı kalır."""
    return girdi.assign(gecikme_sayisi=0, en_uzun_gecikme=0, son_ay_gecikme=0)
