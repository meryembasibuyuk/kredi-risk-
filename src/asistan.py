"""Sonucu soru-cevapla anlatan asistan.

Gemini API anahtarı tanımlıysa cevabı dil modeli üretir; anahtar yoksa ya da çağrı başarısız olursa
kural tabanlı yerel cevaplara düşülür. Asistan karar vermez; yalnızca hesaplanmış sonucu açıklar.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

# biri yoğunsa, kotası doluysa ya da yanıt vermezse sıradaki denenir
MODELLER = ("gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite")
ADRES = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"

TALIMAT = (
        "Findeks, Kredi Kayıt Bürosu'nun (KKB) kredi notu ve rapor hizmetidir; TBB Risk Merkezi ile karıştırma. "
    "Sen akademik bir kredi riski prototipinin Türkçe asistanısın. SONUÇ içinde 'basit_anlat' doğruysa terim "
    "kullanmadan, çok kısa cümlelerle anlat. Gecikme ve oran rakamlarını SONUÇ içindeki "
    "'girdiler' alanından aynen al. Takip sorularında önceki konuşmayı dikkate al. Kredi tutarı sorulursa yalnızca "
    "'kredi_secenekleri' listesini kullan; liste boşsa seçenek hesaplanamadığını söyle. Bu tutarlar onay değil, hesaplanan üst sınırdır: 'alabilirsiniz' deme, 'hesaplanan üst sınır' de ve bankanın "
    "farklı karar verebileceğini kısaca belirt. "
    "Yalnızca aşağıdaki SONUÇ bilgisine ve genel "
    "finansal okuryazarlık bilgisine dayanarak kısa, sade ve samimi cevap ver (en fazla 4 cümle). Doğrudan soruyu "
    "yanıtla. Sayı uydurma. Onay sözü verme, yatırım tavsiyesi verme. Model 2005 Tayvan kredi kartı verisiyle "
    "eğitildi ve Türkiye'ye uyarlandı; bunu ve 'gerçek banka kararı değildir' uyarısını yalnızca veri, güvenilirlik "
    "ya da onay sorulduğunda söyle. REFERANS verilmişse o bilgiyle çelişme ve rakamlarını aynen kullan. SONUÇ'ta ya da "
    "REFERANS'ta olmayan bir oran, sınır ya da tarih sorulursa uydurma; kesin bilgin olmadığını söyle. Soru eksik ya da "
    "anlaşılmazsa (sesten yazıya hatalı dönmüş olabilir) tahmin yürütme, ne sorulduğunu tek cümleyle sor. Uygulamanın bölümleri: Başvuru (form, ekstre fotoğrafı, Karar Ver; sonuçta Risk Pusulası, Karar Rotası, Neden, Ne yapmalıyım, Karne, Kart kuralları, Dene, Detay ve PDF), Bankalar (Kredi hesapla, Bana uygun mu), Model, Diğer (toplu tahmin, maliyet, adalet, Türkiye), Rehber; sağ üstte Giriş ve asistan. Uygulamanın kullanımı sorulursa bunlara göre anlat; bu konu dışı değildir. Konu dışı bir soru gelirse kibarca reddet; konuyla ilgili cevaplara ret cümlesi ekleme."
)


_KONULAR = [
    (("merhaba", "selam", "günaydın", "iyi akşam"), "Merhaba! Sonucunuzun nedenini, riski nasıl düşüreceğinizi ya da \"6 ay zamanında ödersem?\" gibi senaryoları sorabilirsiniz."),
    (("teşekkür", "sağ ol", "sağol"), "Rica ederim. Başka bir senaryo denemek isterseniz yazın."),
    (("nasıl kullan", "nasıl kullanıl", "kılavuz", "rehber", "ne işe yarar bu"), "Üç adım: **Başvuru** bölümünde bilgilerinizi girin (ya da tek tıkla bir örnek seçin), **⚖️ Karar Ver**'e basın, sonra aşağıda sonucu inceleyin. Ayrıntısı **📖 Rehber** bölümünde."),
    (("pusula", "kadran", "ibre"), "Risk Pusulası'nda ibre temerrüt olasılığını gösterir. Yeşil bölge Onayla, sarı Manuel İnceleme, kırmızı Reddet demektir; bölge sınırları seçilen hedef orana göre hesaplanır."),
    (("rota", "durak"), "Karar Rotası sonucun beş adımını gösterir: bilgileriniz, yapay zekâ modeli, güvence kuralları, güven kontrolü ve sonuç. Bir kural kararı değiştirdiyse bunu üçüncü adımda görürsünüz."),
    (("fotoğraf", "ekstre yükle", "ekstremi yükle"), "**Başvuru** bölümündeki *Ekstre fotoğrafından otomatik doldur* kutusuna görseli yükleyin. Yapay zekâ alanları okur; forma aktarmadan önce kontrol edin."),
    (("sesli", "mikrofon", "ses kayd"), "Asistan penceresindeki mikrofona basıp sorunuzu söyleyin. Metin ekrana gelir; kontrol edip **Gönder**'e basın. Bu özellik yalnızca yapay zekâ anahtarı tanımlıyken görünür."),
    (("gizli", "kvkk", "verilerim", "bilgilerim", "saklan"), "Giriş yapmadan bilgileriniz hesaba kaydedilmez. Giriş yaparsanız zaman, risk, karar, tutar ve vade geçmişe yazılır; parola özet olarak saklanır. Yapay zekâ kullanıldığında ilgili içerik Google Gemini'ye gönderilir."),
    (("parola", "şifre", "kayıt ol", "giriş yap", "üye"), "Sağ üstteki **👤 Giriş** düğmesinden hesap açabilirsiniz. Kayıtta e-postanıza gelen kodu girersiniz (e-posta ayarlı kurulumda); parolanızı unutursanız da kodla yenilersiniz. Parola en az 8 karakter, harf ve rakamlı olmalı; 5 hatalı denemede 5 dakika beklenir."),
    (("pdf", "rapor"), "Sonuç hesaplandıktan sonra **🔬 Detay** sekmesinden PDF raporu indirebilirsiniz."),
    (("asgari",), "Asgari ödeme, kart limitine göre dönem borcunun %20'si (100.000 TL'ye kadar), %30'u (200.000 TL'ye kadar) ya da %40'ıdır. Yalnızca asgariyi ödemek kalan borca faiz ve vergi işletir."),
    (("konut", "ev kredisi"), "Konut kredisinde çekebileceğiniz oran evin değerine ve enerji sınıfına bağlıdır (ör. 5 milyon TL'ye kadar A/B sınıfında %90, diğer sınıflarda %70); KKDF ve BSMV yoktur. **🏛️ Bankalar → Konut** bölümünden hesaplayabilirsiniz."),
    (("taşıt", "araç", "araba"), "Taşıt kredisinde oran ve vade aracın değerine bağlıdır: 400.000 TL'ye kadar %70 ve 48 ay, 800.000 TL'ye kadar %50 ve 36 ay, 1.200.000 TL'ye kadar %30 ve 24 ay, 2.000.000 TL'ye kadar %20 ve 12 ay. **🏛️ Bankalar → Taşıt** bölümünden hesaplayabilirsiniz."),
    (("findeks",), "Findeks notu, geçmiş ödeme davranışınızı özetleyen 1-1900 arası bir puandır. Risk modeli bu notu kullanmaz; yalnızca banka ön uygunluğunda dikkate alınır."),
    (("limit kullan",), "Limit kullanım oranı, kart borcunuzun toplam limitinize bölümüdür. Model bunu riski belirleyen bilgilerden biri olarak kullanır."),
    (("güvenilir", "doğru mu", "emin"), "Bu bir akademik prototiptir: model 2005 Tayvan kredi kartı verisiyle eğitildi ve Türkiye'ye uyarlandı. Sonuç gerçek bir banka kararı değildir."),
    (("onaylanır", "onay çıkar", "verirler"), "sonuc"),
    (("nasıl hesapla", "nasıl çalış"), "Model; gecikme geçmişi, limit kullanımı, ödeme oranı ve yaştan temerrüt olasılığını hesaplar. Bu olasılık eşiklerle karşılaştırılıp karar önerisine çevrilir."),
    (("alabil", "ne kadar kredi"), "secenek"),
    (("lime", "lıme"), "SHAP ve LIME modelin kararını açıklayan iki yöntemdir. SHAP her bilginin riski tipik bir müşteriye göre kaç puan değiştirdiğini hesaplar. LIME bilgilerinizi biraz değiştirip modelin tepkisinden, yalnızca sizin çevrenizde geçerli basit bir açıklama çıkarır. LIME grafiği **🔬 Detay** sekmesindedir."),
    (("özel durum", "spesifik"), "Beş özel durum kuralı var: unutulan küçük borç, 90+ gün ağır gecikme, yüksek borç yükü, gelire göre yüksek istenen taksit ve limiti çok kullanıp borcu tam ödeme (yalnızca not). Ayrıntısı **📖 Rehber** bölümünde."),
    (("shap",), "SHAP, her bilginin riskinizi tipik bir müşteriye göre ne kadar artırdığını ya da azalttığını gösterir."),
    (("neden", "niye", "sebep"), "nedenler"),
    (("ne yap", "nasıl", "düşür", "iyileştir", "onay al", "görev"), "gorevler"),
    (("banka", "faiz", "taksit", "kredi çek"), "Banka şartları ve taksitler için **🏛️ Bankalar** sekmesine bakın. Tablo onay tahmini değil, ön değerlendirmedir."),
    (("veri", "kaynak", "tayvan"), "Model, UCI'daki Tayvan kredi kartı verisiyle (2005) eğitildi; Türkiye'ye BDDK takip oranıyla uyarlanıyor."),
    (("algoritma", "model"), "Uygulamada kalibre edilmiş Random Forest kullanılıyor; Lojistik Regresyon ve XGBoost ile karşılaştırıldı."),
    (("risk", "sonuç", "karar"), "sonuc"),
]


def yerel_cevap(soru: str, baglam: dict) -> str:
    q = _sade(soru)
    for anahtarlar, cevap in _KONULAR:
        if not any(a in q for a in anahtarlar):
            continue
        if "risk" not in baglam and cevap in ("secenek", "nedenler", "gorevler", "sonuc"):
            return "Bunu size özel söyleyebilmem için önce **Başvuru** bölümünde *⚖️ Karar Ver* düğmesine basın."
        if cevap == "secenek":
            liste = baglam.get("kredi_secenekleri")
            if not liste:
                return "Mevcut bilgilerle bir kredi tutarı seçeneği hesaplanamadı."
            return "Yaklaşık üst sınırlar (banka onayı değildir):\n\n" + "\n".join(
                f"- {x['Vade (ay)']} ay: en fazla {x['En fazla tutar (TL)']:,} TL".replace(",", ".") for x in liste)
        if cevap == "nedenler":
            return baglam["nedenler"] + "".join(f"\n\nÖzel durum: {d}" for d in baglam["ozel_durumlar"])
        if cevap == "gorevler":
            if not baglam["gorevler"]:
                return "Modele göre riskinizi belirgin düşürecek bir görev yok; ödemelerinizi zamanında yapmaya devam edin."
            return "Sırayla şunları deneyebilirsiniz:\n\n" + "\n".join(f"{i}. {g}" for i, g in enumerate(baglam["gorevler"], 1))
        if cevap == "sonuc":
            return f"Temerrüt riskiniz yaklaşık %{baglam['risk']}, karar önerisi: **{baglam['karar']}**. Bu gerçek bir banka kararı değildir."
        return cevap
    if "risk" not in baglam:
        return ("Bu soruya hazır bir cevabım yok. Şunları sorabilirsiniz:\n\n- Asgari ödeme nedir?\n- Findeks notu nedir?\n"
                "- Konut ya da taşıt kredisinde ne kadar çekebilirim?")
    return ("Bu soruya hazır bir cevabım yok. Şunları deneyebilirsiniz:\n\n- Neden bu sonuç çıktı?\n- Riskimi nasıl düşürürüm?\n"
            "- 3 ay gecikirsem ne olur?\n- Borcumun yarısını ödersem?")


# (anahtar kelimeler, hedef bölüm, düğme yazısı): asistan cevabının altında "beni oraya götür" düğmesi
_YONLER = [
    (("nasıl kullan", "nasıl kullanıl", "kılavuz", "rehber", "pusula", "kadran", "rota", "özel durum", "spesifik", "gizli", "kvkk", "verilerim",
      "bilgilerim"), "rehber", "📖 Rehberi aç"),
    (("konut", "ev kredisi"), "konut", "🏠 Konut kredisi hesabını aç"),
    (("taşıt", "araç", "araba"), "tasit", "🚗 Taşıt kredisi hesabını aç"),
    (("banka", "faiz", "taksit"), "bankalar", "🏛️ Bankaları aç"),
    (("shap", "algoritma", "model nasıl", "veri kaynağı", "güvenilir"), "model", "🔍 Model sayfasını aç"),
]


def _sade(soru: str) -> str:
    return soru.replace("İ", "i").replace("I", "ı").lower()


def yonlendirme(soru: str) -> tuple[str, str] | None:
    """Soruyla ilgili bir bölüm varsa (hedef, düğme yazısı) döndürür."""
    q = _sade(soru)
    return next(((hedef, yazi) for anahtarlar, hedef, yazi in _YONLER if any(a in q for a in anahtarlar)), None)


_SONUCLU = ("Neden bu sonuç çıktı?", "Riskimi nasıl düşürürüm?", "Ne kadar kredi alabilirim?",
            "6 ay zamanında ödersem?", "Karar Rotası nedir?", "Asgari ödeme nedir?")
_SONUCSUZ = ("Asgari ödeme nedir?", "Findeks notu nedir?", "Konut kredisinde ne kadar çekerim?",
             "Bu uygulama nasıl kullanılır?", "Taşıt kredisinde vade kaç ay?", "Bilgilerim saklanıyor mu?")


def oneri_sorular(sorulanlar, sonuc_var: bool) -> list[str]:
    """Henüz sorulmamış üç örnek soru; hepsi sorulduysa baştan başlar."""
    havuz = _SONUCLU if sonuc_var else _SONUCSUZ
    sorulmus = set(sorulanlar)
    return ([s for s in havuz if s not in sorulmus] + [s for s in havuz if s in sorulmus])[:3]


def _hata_metni(hata: Exception) -> str:
    """Ekranda gösterilecek kısa hata; anahtar ya da istek içeriği yazılmaz."""
    if not isinstance(hata, urllib.error.HTTPError):
        return type(hata).__name__
    try:
        neden = json.load(hata)["error"]["status"]
    except (OSError, ValueError, KeyError, TypeError):
        neden = hata.reason
    return f"HTTP {hata.code} {neden}"


def gemini_iste(govde: dict, anahtar: str, sure: int = 20) -> tuple[str, str | None]:
    """İsteği sırayla modellere gönderir; (metin, hata) döndürür."""
    hata = None
    for model in MODELLER:
        istek = urllib.request.Request(ADRES.format(model), data=json.dumps(govde).encode("utf-8"),
                                       headers={"Content-Type": "application/json", "x-goog-api-key": anahtar.strip()})
        try:
            with urllib.request.urlopen(istek, timeout=sure) as yanit:
                veri = json.load(yanit)
            metin = "".join(p.get("text", "") for p in veri["candidates"][0]["content"]["parts"]).strip()
            if metin:
                return metin, None
            hata = "boş yanıt"
        except urllib.error.HTTPError as e:
            hata = _hata_metni(e)
            if e.code not in (404, 429, 500, 503, 504):  # anahtar/istek hatası: başka model de işe yaramaz
                break
        except (OSError, ValueError, KeyError, IndexError) as e:
            hata = _hata_metni(e)
    return "", hata


def cevapla(soru: str, baglam: dict, anahtar: str | None = None, gecmis=()) -> tuple[str, bool, str | None]:
    """(cevap, yapay zekâ modeli mi üretti, model çağrısı hatası) döndürür."""
    hata = None
    if anahtar:
        talimat = TALIMAT + "\nSONUÇ: " + json.dumps(baglam, ensure_ascii=False)
        referans = yerel_cevap(soru, baglam)  # bilinen konularda model, projedeki doğrulanmış metne dayanır
        if referans in {c for _, c in _KONULAR}:  # yalnızca sabit bilgi metinleri
            talimat += "\nREFERANS: " + referans
        govde = {"systemInstruction": {"parts": [{"text": talimat}]},
                 "contents": [{"role": rol, "parts": [{"text": metin[:800]}]}
                              # ekrana eklenen hata/kota notu geçmişe taşınmaz
                              for q, c in list(gecmis)[-4:]
                              for rol, metin in (("user", q), ("model", c.split("\n\n_")[0]))]
                 + [{"role": "user", "parts": [{"text": soru[:500]}]}]}
        metin, hata = gemini_iste(govde, anahtar)
        if metin:
            return metin, True, None
    return yerel_cevap(soru, baglam), False, hata
