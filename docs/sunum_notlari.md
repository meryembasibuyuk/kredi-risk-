# Sunum Notları

## Demo akışı (yaklaşık 3-4 dakika)

Başvuru bölümündeki **🎬 Tek tıkla dene** düğmeleri örnek kişiyi doldurur ve sonucu hemen hesaplar.

1. **✅ Düzenli ödeyen**: risk yaklaşık %2, Onayla. "Neden?" sekmesini ve SHAP açıklamasını gösterin.
2. **🧾 Küçük borcunu unutan**: model yaklaşık %18 ile Manuel İnceleme der, kural Onayla'ya yumuşatır.
3. **💸 Geliri yetmeyen**: model %2 ile Onayla der ama 500.000 TL'lik taksit gelire sığmadığı için Manuel İnceleme olur.
   "Model geliri görmez, bunu açık bir kural yapar" deyin.
4. **⚠️ Sürekli geciken**: yaklaşık %34, Manuel İnceleme. "Ne yapmalıyım?" sekmesini açın.
5. **🏛️ Bu sonuca göre bankaları gör**, ardından **Kredi hesapla** (İhtiyaç / Konut / Taşıt, en uygun 3 teklif).
6. Sağ üstten **Asistana sor**: "Riskimi nasıl düşürürüm?" → "6 ay zamanında ödersem?" İnternet ya da Gemini takılırsa
   hazır cevaplar çalışır.
7. Zaman kalırsa **PDF raporu**, **🔍 Model** (ROC, kalibrasyon) ve **Giriş** ile risk geçmişi.

- **E-posta doğrulama:** kayıt olurken adrese 6 haneli kod gider; kod doğrulanmadan hesap açılmaz. Kodun ve parolanın yalnızca özeti saklanır.

## Olası sorular

**Asistan kararı kendisi mi veriyor?** Hayır. Kararı model ve açık kurallar verir; yapay zekâ (Gemini) hesaplanan sonucu
sade dille anlatır. "Ya şöyle yaparsam?" rakamlarını dil modeli değil, risk modeli hesaplar. Yine de yazdığı cevaplar
hatalı olabilir.

**Asistana hangi bilgiler gidiyor?** Soru, son mesajlar, sonuç özeti, gecikme ve oran bilgileri ve kredi seçenekleri
Google Gemini'ye gönderilir; ad ve parola gönderilmez.

**Veri nereden?** UCI Default of Credit Card Clients (Tayvan, 2005, 30.000 kayıt, CC BY 4.0). Türkiye'de birey bazlı açık
temerrüt verisi bulamadık; düzey BDDK takip oranıyla uyarlanıyor (`docs/veri_kaynaklari.md`).

**Hangi algoritmalar?** Lojistik Regresyon, Random Forest, XGBoost. Kalibre Random Forest kullanılıyor; test ROC-AUC 0.764.

**SHAP ne işe yarıyor?** Her bilginin riski kaç puan artırdığını ya da azalttığını gösterir. Neden-sonuç kanıtı değildir.

**Neden özel durum kuralları var?** Model gecikmenin tutarını ve yalnızca oranları görür. Küçük bir unutulan borç ile büyük
bir borç onun için aynıdır. Kurallar açık, gerekçeli ve kararı en fazla bir kademe değiştirir.

**Ağır gecikmeli biri neden Reddet almıyor?** Türkiye modunda olasılık düşük temerrüt oranına (%5,70) göre aşağı kayar;
Tayvan ölçeğinde yaklaşık %70 olan risk %34 görünür, Reddet eşiği ise %50'dir. Bu yüzden Türkiye modunda Reddet çok seyrektir
(test kümesinde ağırlıklı yaklaşık %0,3). Bu bir sınırlılıktır; gerçek Türkiye verisiyle yeniden eğitim ve eşik seçimi gerekir.

**Gelir hesaba katılıyor mu?** Model geliri görmez (eğitim verisinde yok). Mevcut taksitler net gelirin %50'sini aşarsa
özel durum kuralı otomatik onayı engeller. %50 sınırı bir referans varsayımdır (Akbank'ın yayımladığı değer).

**Bankalar onaylar mı?** Bilemeyiz. Banka kriterleri gizlidir; tablo yalnızca yayımlanmış şartlara dayalı ön değerlendirmedir.

**Sırada ne var?** Kalıcı veritabanı, mobil uygulama, gerçek Türkiye verisiyle doğrulama.

**Parolalar nasıl korunuyor?** Düz metin saklanmaz (PBKDF2, kullanıcıya özel tuz). Parola harf ve rakam içermeli; 5 yanlış
denemede 5 dakika kilitlenir. E-posta/SMS doğrulaması yoktur; gerçek bir bankada merkezi kimlik sağlayıcı ve çok adımlı
doğrulama gerekir.

## Projeye özgü iki öğe (sonuç ekranında gösterin)

- **Risk Pusulası:** "Riski ve karar bölgelerini tek bakışta okutuyor."
- **Karar Rotası:** "Açıklanabilirlik yalnızca SHAP değil: modelin ne dediğini, hangi kuralın devreye girdiğini ve modelin ne kadar
  emin olduğunu adım adım gösteriyoruz."
- Hoca "Bunun farkı ne?" derse: "Çoğu demo yalnızca bir skor verir; burada skorun nasıl karara dönüştüğü de görünüyor."
