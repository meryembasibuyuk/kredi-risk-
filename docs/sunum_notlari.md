# Sunum Notları

## Demo akışı (yaklaşık 3-4 dakika)

1. **Güvenli profil** seçip **⚖️ Karar Ver**: risk yaklaşık %2, Onayla. "Başlıca nedenler" ve "SHAP nedir?" bölümünü gösterin.
2. **🧾 Unutulan küçük borç örneği** → **⚖️ Karar Ver**: model yaklaşık %18 ile Manuel İnceleme der, kural Onayla'ya yumuşatır.
3. **Riskli profil** → **⚖️ Karar Ver**: model yaklaşık %34 ile Manuel İnceleme der. "Kaç ayda onay bölgesine girerim?" planını açın.
4. **🏛️ Bankalar** sekmesi: ön uygunluk tablosu ve kredi sihirbazı.
5. **🔍 Model** sekmesi: algoritma karşılaştırması, ROC, kalibrasyon.
6. Zaman kalırsa kenar çubuğundan giriş yapıp risk geçmişini gösterin.

## Yeni özellikler (demoda 1 dakika)

- **Kredi koçu** (Ne yapmalıyım? sekmesi): riski en çok düşüren görevler ve ilerleme çubuğu.
- **Kredi sihirbazı** (Bankalar sekmesi): vadeye göre hesaplanan üst sınır ve taksit.
- **Asistana sor** (sağ üstteki düğme): "Ne kadar kredi alabilirim?" → "Peki 24 ay için?" → "6 ay zamanında ödersem?" sorularını sorun.
  "Basit anlat" seçeneğini gösterin. İnternet ya da Gemini takılırsa hazır cevaplar çalışır.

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

**Parolalar güvenli mi?** Düz metin saklanmaz (tuzlu PBKDF2). Yine de prototiptir ve kayıtlar sunucuda kalıcı olmayabilir.

**Sırada ne var?** Kalıcı veritabanı, mobil uygulama, gerçek Türkiye verisiyle doğrulama.

**Parolalar nasıl korunuyor?** Düz metin saklanmaz (PBKDF2, kullanıcıya özel tuz). Parola harf ve rakam içermeli; 5 yanlış
denemede 5 dakika kilitlenir. E-posta/SMS doğrulaması yoktur; gerçek bir bankada merkezi kimlik sağlayıcı ve çok adımlı
doğrulama gerekir.
