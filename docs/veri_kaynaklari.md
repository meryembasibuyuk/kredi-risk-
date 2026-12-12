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
| BDDK vade kademeleri | `data/external/bddk_vade_kurallari.csv` | Eklendi (BDDK 13.02.2025 tarihli, 11152 sayılı karar; 8 Aralık 2026'da ikincil kaynaklarla karşılaştırıldı, resmi metinle teyit edilmeli) |
| BDDK takip oranları | `data/external/bddk_takip_oranlari.csv`: kredi kartı %5,70, ihtiyaç kredisi %6,75, sektör %3,20 (2 Ekim 2026). **Türkiye senaryosunun hedef temerrüt oranı** | Eklendi (haber sitesi aktarımıyla; resmi BDDK haftalık bülteniyle teyit edilmeli) |
| TBB Risk Merkezi negatif nitelikli raporu | `data/external/tbb_takip.csv`: yasal takibe giren kişi sayısı, 2026-07 ... 2026-10. Yalnızca bağlam | Ekim 2026'ya kadar güncellendi |
| Banka kriterleri ve referans faiz | `data/external/banka_kriterleri.csv` | 13 banka eklendi; resmi site veya ikincil kaynak, her satırda URL ve tarih |

### Neden Türkiye için birey bazlı eğitim verisi yok?

Türkiye'de bireysel kredi/kart temerrüdünü birey düzeyinde içeren, kamuya açık ve lisansı belgeli bir veri seti bulunmamaktadır;
BDDK ve TBB Risk Merkezi yalnızca toplu (agregat) istatistik yayımlar. Bu nedenle davranışsal ilişki UCI verisinden öğrenilir,
**temerrüt düzeyi ve karar eşikleri** ise güncel BDDK takip oranına göre Türkiye'ye uyarlanır (bkz. `docs/model_notlari.md`).
Birey bazlı Türkiye verisi (ör. bir bankadan anonimleştirilmiş veri) sağlanırsa model doğrudan o veriyle yeniden eğitilmelidir.

## 3. Sentetik / örnek veri

`data/external/ornek_profiller.csv` içindeki kişiler **sentetiktir**, gerçek kişileri
temsil etmez. Uygulamanın Türkiye senaryolarında nasıl davrandığını göstermek içindir.

## 4. Ham veri kuralı

Ham veri değiştirilmez. İşlenmiş veriler `data/processed/` altına yazılır.

## 5. Banka modülünün sınırları

- Bankaların onay kriterleri ve risk iştahı kamuya açık değildir. Modül onay tahmini değil, **ön değerlendirmedir**.
- Bankaların çoğu asgari gelir ve borç/gelir eşiği yayımlamaz. Yalnızca yaş (18), belgelenmiş gelir, azami vade ve
  (Akbank için) %50 taksit/gelir sınırı kaynaklıdır. Diğer bankalarda %50 referans değer kullanılır ve bu bir varsayımdır.
- Referans faizler ikincil bir siteden alınmıştır (Kasım-Aralık 2026), aylık varsayılmıştır ve günlük değişir.
- Yapı Kredi için kaynak sayfada kural metni okunamadı, Garanti BBVA için faiz alınamadı; eksik faiz yerine diğer bankaların ortancası kullanılır ve ekranda belirtilir.
- Şekerbank, Fibabanka, Anadolubank, Alternatif Bank ve katılım bankaları henüz eklenmedi.
