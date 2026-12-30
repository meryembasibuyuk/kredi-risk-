# Veri Kaynakları ve Lisanslar

## 1. Model eğitim verisi

| Alan | Bilgi |
|---|---|
| Ad | Default of Credit Card Clients |
| Kaynak | UCI Machine Learning Repository, veri seti no 350 |
| Bağlantı | https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients |
| DOI | https://doi.org/10.24432/C55S3H |
| Oluşturan | I-Cheng Yeh |
| Kapsam | Tayvan, Nisan-Eylül 2005 aylık ödeme kayıtları |
| Boyut | 30.000 kayıt, 23 açıklayıcı değişken, ikili hedef (bir sonraki ay temerrüt) |
| Lisans | CC BY 4.0 (atıf zorunlu) |

**Atıf:** Yeh, I. (2009). *Default of Credit Card Clients* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C55S3H

**Sınırlılık:** Veri Tayvan kredi kartı müşterilerine aittir ve 2005 dönemini kapsar. Türkiye'deki
bireysel kredi kararlarını doğrudan temsil etmez. Türkiye uyarlaması oransal özelliklerle
(limit kullanım oranı, ödeme oranı, gecikme sayısı) ve aşağıdaki kamuya açık kaynaklarla yapılmıştır.

## 2. Türkiye'ye özgü kamuya açık kaynaklar

| Kaynak | Kullanım | Durum |
|---|---|---|
| Findeks kredi notu bantları (1-1900) | `data/external/findeks_bantlari.csv` | Eklendi |
| TCMB EVDS faiz istatistikleri | Ortalama kredi faizi (API anahtarı gerekir) | Yapılacak, seri kodu doğrulanmalı |
| BDDK kararları (bddk.org.tr) | Yasal sınırlar (kart limiti / gelir vb.) | Yapılacak, resmi siteden teyit edilmeli |
| BDDK vade kademeleri | `data/external/bddk_vade_kurallari.csv` | 17.12.2026 kararına güncellendi (aşağıdaki tablo) |
| BDDK takip oranları | `data/external/bddk_takip_oranlari.csv`: kredi kartı %5,70, ihtiyaç kredisi %6,75, sektör %3,20 (2 Ekim 2026). **Türkiye senaryosunun hedef temerrüt oranı** | Eklendi (haber sitesi aktarımıyla; resmi BDDK haftalık bülteniyle teyit edilmeli) |
| TBB Risk Merkezi negatif nitelikli raporu | `data/external/tbb_takip.csv`: yasal takibe giren kişi sayısı, 2026-07 ... 2026-10. Yalnızca bağlam | Ekim 2026'ya kadar güncellendi |
| Banka kriterleri ve referans faiz | `data/external/banka_kriterleri.csv` | 13 banka eklendi; resmi site veya ikincil kaynak, her satırda URL ve tarih |

### Neden Türkiye için birey bazlı eğitim verisi yok?

Türkiye'de bireysel kredi/kart temerrüdünü birey düzeyinde içeren, kamuya açık ve lisansı belgeli bir veri seti bulunmamaktadır;
BDDK ve TBB Risk Merkezi yalnızca toplu (agregat) istatistik yayımlar. Bu nedenle davranışsal ilişki UCI verisinden öğrenilir,
**temerrüt düzeyi ve karar eşikleri** ise güncel BDDK takip oranına göre Türkiye'ye uyarlanır (bkz. `docs/model_notlari.md`).
Birey bazlı Türkiye verisi (ör. bir bankadan anonimleştirilmiş veri) sağlanırsa model doğrudan o veriyle yeniden eğitilmelidir.

### Kredi ve kart kuralları (24-25 Aralık 2026)

Resmi kaynakla karşılaştırılanlar (25 Aralık 2026):

| Kural | Resmi kaynak |
|---|---|
| Vade sınırları (17.12.2026) | https://www.bddk.org.tr/Duyuru/EkGetir/4326?ekId=952 |
| Asgari ödeme oranları (Karar 11605, 19.11.2026) | https://www.bddk.org.tr/Mevzuat/DokumanGetir/1353 |
| Kart azami faiz oranları | https://www.tcmb.gov.tr/wps/wcm/connect/TR/TCMB+TR/Main+Menu/Istatistikler/Bankacilik+Verileri/Kredi_Karti_Islemlerinde_Uygulanacak_Azami_Faiz_Oranlari ; yeni dilimler: https://www.aa.com.tr/tr/ekonomi/tcmbden-kredi-karti-azami-faiz-oranlari-finansal-tuketici-ve-ticari-musterilere-uygulanan-ucretlere-iliskin-duzenleme/4163257 |
| Gelire göre limit uygulaması (Karar 11628, 24.12.2026) | https://www.bddk.org.tr/Mevzuat/DokumanGetir/1364 |

İlk kullanılan kaynaklar (vergi oranları yalnızca ikincil kaynaktan):

| Kural | Kaynak |
|---|---|
| İhtiyaç kredisi vadesi: 250.000 TL'ye kadar 36 ay, üstü 24 ay (BDDK 17.12.2026) | https://hesap.com/hesap-defteri/ihtiyac-kredisi-vade-siniri |
| Asgari ödeme: %20 / %30 / %40, sınırlar 100.000 ve 200.000 TL (BDDK 19.11.2026) | https://ekonomi.haber7.com/ekonomi/haber/3678488-bddk-kredi-karti-asgari-odeme-oranlarini-yeniden-belirledi |
| Azami akdi faiz %3,08 / %3,58 / %4,08; dilimler 01.01.2027'de 40.000 ve 200.000 TL olur | https://hukukcularevi.com/hukuk-gundemi/tcmb-kredi-karti-azami-faiz-oranlari-1-aralik-2026-referans-oran-2-94/ |
| Kart limiti: ilk yıl gelirin 2, sonra 4 katı | https://indigodergisi.com/2026/12/kredi-karti-limitleri-gelir/ |
| İhtiyaç kredisinde KKDF %15 + BSMV %15 (kartta da aynı varsayıldı) | https://www.kredikolay.net/blog/bsmv-iadesi-alinir-mi |

### Konut ve taşıt kredisi (25 Aralık 2026)

| Veri | Kaynak |
|---|---|
| Konut ve taşıt kredi/değer oranları, taşıt vadeleri (ikincil kaynak, resmi metinle teyit edilmeli) | https://bankaci.app/tr/yasal-sinirlar |
| Konut faizleri (1.000.000 TL, 120 ay) | https://www.doviz.com/kredi-karsilastirma/konut-kredisi |
| Taşıt faizleri (200.000 TL, 24 ay; sayfada kontrol tarihi yok) | https://www.enuygunfinans.com/kredi/tasit/karsilastir/24-ay-vade-ile-200000-tl/ |

Model yalnızca kredi kartı davranışından eğitildiği için konut ve taşıt kredisinde onay tahmini yapılmaz; yalnızca hesaplama gösterilir.

## 3. Sentetik / örnek veri

`data/external/ornek_profiller.csv` içindeki kişiler **sentetiktir**, gerçek kişileri
temsil etmez. Uygulamanın Türkiye senaryolarında nasıl davrandığını göstermek içindir.

## 4. Ham veri kuralı

Ham veri değiştirilmez. İşlenmiş veriler `data/processed/` altına yazılır.

## 5. Banka modülünün sınırları

- Bankaların onay kriterleri ve risk iştahı kamuya açık değildir. Modül onay tahmini değil, **ön değerlendirmedir**.
- Bankaların çoğu asgari gelir ve borç/gelir eşiği yayımlamaz. Yalnızca yaş (18), belgelenmiş gelir, azami vade ve
  (Akbank için) %50 taksit/gelir sınırı kaynaklıdır. Diğer bankalarda %50 referans değer kullanılır ve bu bir varsayımdır.
- Referans faizler 30 Aralık 2026'da güncellendi: çoğu banka doviz.com karşılaştırmasından (50.000 TL, 24 ay, standart ürün), QNB hesapkurdu.com'dan; İş Bankası ve Yapı Kredi 26 Aralık tarihli bir haber derlemesinden (hardwarelab.net; İş Bankası bandının alt ucu). Konut faizleri aynı gün kontrol edildi ve değişmedi; taşıt kaynağında tarih yok. Aylık varsayılmıştır ve günlük değişir.
- Yapı Kredi için kaynak sayfada kural metni okunamadı. Bir bankanın faizi eksikse diğerlerinin ortancası kullanılır ve ekranda belirtilir.
- Şekerbank, Fibabanka, Anadolubank, Alternatif Bank ve katılım bankaları henüz eklenmedi.
