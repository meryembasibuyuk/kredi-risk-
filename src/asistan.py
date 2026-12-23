"""Sonucu soru-cevapla anlatan asistan.

Gemini API anahtarı tanımlıysa cevabı dil modeli üretir; anahtar yoksa ya da çağrı başarısız olursa
kural tabanlı yerel cevaplara düşülür. Asistan karar vermez; yalnızca hesaplanmış sonucu açıklar.
"""
from __future__ import annotations

import json
import urllib.request

MODEL = "gemini-3.8-flash"
ADRES = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

TALIMAT = (
    "Sen akademik bir kredi riski prototipinin Türkçe asistanısın. Yalnızca aşağıdaki SONUÇ bilgisine ve genel "
    "finansal okuryazarlık bilgisine dayanarak kısa ve sade cevap ver (en fazla 5 cümle). Sayı uydurma. Onay sözü "
    "verme, yatırım tavsiyesi verme. Model 2005 Tayvan kredi kartı verisiyle eğitildi ve Türkiye'ye uyarlandı; "
    "gerçek banka kararı değildir. Konu dışı soruları kibarca reddet."
)

_KONULAR = [
    (("shap",), "SHAP, her bilginin riskinizi tipik bir müşteriye göre ne kadar artırdığını ya da azalttığını gösterir."),
    (("neden", "niye", "sebep"), "nedenler"),
    (("ne yap", "nasıl", "düşür", "iyileştir", "onay al", "görev"), "gorevler"),
    (("banka", "faiz", "taksit", "kredi çek"), "Banka şartları ve taksitler için **🏛️ Bankalar** sekmesine bakın. Tablo onay tahmini değil, ön değerlendirmedir."),
    (("veri", "kaynak", "tayvan"), "Model, UCI'daki Tayvan kredi kartı verisiyle (2005) eğitildi; Türkiye'ye BDDK takip oranıyla uyarlanıyor."),
    (("algoritma", "model"), "Uygulamada kalibre edilmiş Random Forest kullanılıyor; Lojistik Regresyon ve XGBoost ile karşılaştırıldı."),
    (("risk", "sonuç", "karar"), "sonuc"),
]


def yerel_cevap(soru: str, baglam: dict) -> str:
    q = soru.replace("İ", "i").replace("I", "ı").lower()
    for anahtarlar, cevap in _KONULAR:
        if not any(a in q for a in anahtarlar):
            continue
        if cevap == "nedenler":
            return baglam["nedenler"] + "".join(f"\n\nÖzel durum: {d}" for d in baglam["ozel_durumlar"])
        if cevap == "gorevler":
            if not baglam["gorevler"]:
                return "Modele göre riskinizi belirgin düşürecek bir görev yok; ödemelerinizi zamanında yapmaya devam edin."
            return "Sırayla şunları deneyebilirsiniz:\n\n" + "\n".join(f"{i}. {g}" for i, g in enumerate(baglam["gorevler"], 1))
        if cevap == "sonuc":
            return f"Temerrüt riskiniz yaklaşık %{baglam['risk']}, karar önerisi: **{baglam['karar']}**. Bu gerçek bir banka kararı değildir."
        return cevap
    return "Bunu yanıtlayamıyorum. Sonucunuzun nedenini, ne yapabileceğinizi, veri kaynağını ya da bankaları sorabilirsiniz."


def _gemini(soru: str, baglam: dict, anahtar: str) -> str:
    govde = {"systemInstruction": {"parts": [{"text": TALIMAT + "\nSONUÇ: " + json.dumps(baglam, ensure_ascii=False)}]},
             "contents": [{"role": "user", "parts": [{"text": soru[:500]}]}]}
    istek = urllib.request.Request(ADRES, data=json.dumps(govde).encode("utf-8"),
                                   headers={"Content-Type": "application/json", "x-goog-api-key": anahtar})
    with urllib.request.urlopen(istek, timeout=30) as yanit:
        veri = json.load(yanit)
    return "".join(p.get("text", "") for p in veri["candidates"][0]["content"]["parts"]).strip()


def cevapla(soru: str, baglam: dict, anahtar: str | None = None) -> tuple[str, bool]:
    """(cevap, yapay zekâ modeli mi üretti) döndürür."""
    if anahtar:
        try:
            metin = _gemini(soru, baglam, anahtar)
            if metin:
                return metin, True
        except (OSError, ValueError, KeyError, IndexError):
            pass  # ağ, kota ya da beklenmeyen yanıt: yerel cevaba düş
    return yerel_cevap(soru, baglam), False
