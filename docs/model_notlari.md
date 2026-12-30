# Model Notları (v2: oransal özellikler)

Güncel model `python src/train.py` ile üretilir. Çıktılar: `models/kredi_risk_modeli_oransal.pkl`
ve `models/model_metadata.json` (özellikler, eşikler, test metrikleri). Uygulama (`app/app.py`)
eşikleri ve modeli yalnızca bu dosyalardan okur; eşikleri kodda elle yazmaya gerek yoktur.

## Neden yeniden eğitildi?

- Eski model (`notebooks/eski/`) Tayvan doları cinsinden ham tutarlarla eğitilmişti; TL ile kullanılamaz.
- Uygulamadaki eşikler (0.20 / 0.40) ile notebook'ta seçilen eşik (0.15) birbiriyle uyumsuzdu.

## Özellikler (6 adet, `src/features.py`)

`limit_kullanim_orani`, `odeme_orani`, `gecikme_sayisi`, `en_uzun_gecikme`, `son_ay_gecikme`, `AGE`.
Oranlar para birimine bağımlı değildir. `SEX` kullanılmaz. Gelir bilgisi UCI verisinde yoktur; gelir
ve borç/gelir oranı banka kuralı katmanında (`data/external/banka_kriterleri.csv`) ele alınacaktır.

## Karşılaştırma (egitim verisinde 5 katlı çapraz doğrulama, kalibre RF)

| Özellik kümesi | ROC-AUC | Brier |
|---|---|---|
| 22 ham özellik (eski) | 0.7779 | 0.1358 |
| 5 oransal özellik | 0.7601 | 0.1413 |
| **6 oransal özellik (seçilen)** | 0.7687 | 0.1358 |

Para birimine bağımsızlığın bedeli yaklaşık 0.01 ROC-AUC'dir.

## Eşik seçimi (tek kaynak: model_metadata.json)

- Eşikler yalnızca **eğitim verisinin out-of-fold olasılıklarıyla** seçilir; test verisi yalnızca son değerlendirmede kullanılır.
- `esik_onay`: yanlış onay maliyeti 5, yanlış ret maliyeti 1 varsayımıyla toplam maliyeti en azaltan eşik (0.20).
- `esik_red = 0.50`: kalibre olasılık 0.5 ve üzeri, temerrüdün temerrütsüzlükten daha olası olduğu anlamına gelir.
- Bölgeler: **Onayla** (p < 0.20), **Manuel İnceleme** (0.20 - 0.50), **Reddet** (p ≥ 0.50).
  Riskli başvurular otomatik reddedilmez; yalnızca yüksek riskliler reddedilir, ara bölge insan incelemesine gider.
- Maliyet oranı (5:1) bir varsayımdır, gerçek bir bankanın maliyetini temsil etmez.

## Kalibrasyon yöntemi ve güven aralıkları

- `src/train.py`, eğitim verisinde 5 katlı OOF Brier skoruna göre sigmoid ve isotonic kalibrasyonu karşılaştırır ve daha iyisini seçer
  (sigmoid 0.1358, isotonic 0.1353; seçilen: isotonic). Seçim `model_metadata.json` içinde kayıtlıdır.
- `reports/model_karsilastirma.md` modellerin ROC-AUC / PR-AUC / Brier değerleri için %95 bootstrap güven aralıkları ve eşleştirilmiş
  AUC farklarını içerir: Lojistik Regresyon ağaç modellerinden anlamlı biçimde düşüktür (≈ -0.017), Random Forest ile XGBoost arasındaki
  fark ise 0'dan ayırt edilemez. Bu yüzden model seçimi yalnızca AUC'ye değil, kalibrasyon ve yorumlanabilirliğe de dayanır.

## Türkiye uyarlaması

Model Tayvan'daki %22,1'lik temerrüt oranına göre kalibredir; Türkiye'de güncel BDDK takip oranı kredi kartında %5,70,
ihtiyaç kredisinde %6,75'tir (2 Ekim 2026). Uygulamada varsayılan mod Türkiye'dir:

1. **Olasılık uyarlaması:** logit kaydırması (`decision_support.taban_orani_duzelt`).
2. **Eşiğin yeniden seçimi:** aynı olasılık kaydırması ve önem ağırlıkları (temerrüt: hedef/kaynak, temerrütsüz: (1-hedef)/(1-kaynak))
   ile maliyet-optimal onay eşiği eğitim verisinin out-of-fold tahminlerinde yeniden hesaplanır
   (`decision_support.hedef_orana_gore_esik`; Tayvan oranında ağırlık 1 olduğundan eski eşik 0.20 aynen çıkar).
   Kredi kartı hedefi (%5,70) için eşik 0.16'dır; `model_metadata.json > turkiye` içinde kayıtlıdır.
3. **Sonuç (test verisi, Türkiye oranına göre ağırlıklı):** Onayla %92,3 (temerrüt %3,8), Manuel İnceleme %7,4 (%27), Reddet %0,3.
   Düşük taban oranında kalibre olasılığın %50'yi geçmesi nadirdir; bu yüzden Reddet bölgesi dardır ve ara bölge insan incelemesine gider.

Varsayımlar ve sınırlar: (a) özellik-temerrüt ilişkisinin Türkiye'de de aynı olduğu, (b) BDDK takip oranının (stok oranı) modelin
"bir sonraki ay temerrüt" tanımıyla birebir aynı olmadığı, (c) maliyet oranının (5:1) varsayım olduğu. Bu nedenle çıktı bir
karar değil, karar destek önerisidir. Birey bazlı Türkiye verisi bulunursa ilk iş modelin bu veriyle yeniden eğitilmesi olmalıdır.

## Dış doğrulama (Give Me Some Credit)

İkinci bir bağımsız veri setiyle (Kaggle, ABD, 2011, 150.000 kayıt) iki yönlü aktarım denendi; ayrıntı `reports/dis_dogrulama.md`,
kod `src/dis_dogrulama.py`. İki veri setinde ortak olan 4 özellik kullanıldı (limit kullanım oranı, gecikme sayısı, en uzun gecikme, yaş).
Üretimdeki model bu analizle değiştirilmemiştir. GMSC verisi lisans nedeniyle repoda tutulmaz; Kaggle'dan indirilip `data/raw/GiveMeSomeCredit/` altına konur.

| Senaryo | ROC-AUC [%95 GA] | ECE | Taban oranı düzeltmeli ECE |
|---|---|---|---|
| UCI → UCI test (iç) | 0.753 [0.736, 0.768] | 0.018 | - |
| GMSC → GMSC test (iç) | 0.850 [0.840, 0.858] | 0.004 | - |
| UCI → GMSC (aktarım) | 0.786 [0.781, 0.791] | 0.104 | 0.020 |
| GMSC → UCI (aktarım) | 0.718 [0.711, 0.725] | 0.107 | 0.088 |

Bulgular:
- **Sıralama yeteneği aktarılır.** UCI'da eğitilen model GMSC'de 0.786 ROC-AUC alır; davranış sinyali (gecikme, limit kullanımı) iki ülkede ve iki hedef tanımında tutarlıdır.
  GMSC'nin hedefi daha kolay tahmin edilir olduğu (iç AUC 0.850) için bu, "model GMSC'de daha iyi" değil, "sinyal aktarılabilir" olarak okunmalıdır.
- **Kalibrasyon aktarılmaz, taban oranı düzeltmesi onu onarır.** Düzeltmesiz ECE 0.104, düzeltmeli 0.020. Bu, Türkiye uyarlamasında kullanılan logit kaydırmasını
  bağımsız bir veriyle destekler. Düzeltmeli sütun bir üst sınırdır: burada hedef oran biliniyor, Türkiye'de ise BDDK oranı bir varsayımdır.
- **Açıklamalar çoğunlukla tutarlıdır.** SHAP önem sırası aynıdır (yalnızca 4 özellik olduğu için bu kaba bir göstergedir). Gecikme ve limit kullanımında yön aynıdır;
  **yaşta yön zıttır** (UCI +0.44, GMSC -0.91). Yaş en tutarsız özelliktir ve modelde ağırlığı düşüktür (UCI'da %5,6).

Sınırlılık: iki veri seti farklı ülke, dönem, ürün ve hedef tanımına sahiptir; bu analiz Türkiye'de doğruluk kanıtı değildir.

## Test sonuçları (6.000 müşteri, bir kez değerlendirildi)

ROC-AUC 0.7642, PR-AUC 0.5448, KS 0.4083, Gini 0.5283, Brier 0.1372.

| Karar | Müşteri payı | Gerçek temerrüt oranı |
|---|---|---|
| Onayla | %67.9 | %12.1 |
| Manuel İnceleme | %19.4 | %29.1 |
| Reddet | %12.7 | %65.2 |

Bölgeler artan risk sırasındadır (genel temerrüt oranı %22.1).

## Eski model

İlk sürüm (22 ham özellik, Tayvan doları tutarlarıyla, ROC-AUC ≈ 0.776) uygulamadan kaldırıldı; model dosyaları repodan silindi.
Süreç kaydı olarak yalnızca `notebooks/eski/03_model_egitimi_eski_22_ozellik.ipynb` (çıktılarıyla) saklanır.

## Sınırlılıklar: veri ve uygulama alanı uyumsuzluğu

- **Hedef değişken:** UCI verisi, Tayvan'daki kredi kartı müşterilerinin bir sonraki ay temerrüdünü içerir (2005). Uygulamadaki
  banka modülü ise Türkiye'de ihtiyaç kredisi ön uygunluğunu gösterir. Bu iki alan aynı değildir; model çıktısı ihtiyaç kredisi
  için doğrulanmış bir risk tahmini olarak yorumlanmamalıdır.
- **Taban oranı:** Kalibre olasılıklar %22,1'lik eğitim temerrüt oranına bağlıdır. Hedef popülasyonun oranı farklıysa olasılıklar
  sistematik olarak sapar. `decision_support.taban_orani_duzelt` logit uzayında sabit kaydırma (prior shift düzeltmesi) uygular;
  uygulamada varsayılan olarak BDDK kredi kartı takip oranı kullanılır ("⚙️ Hesaplama ayarı" bölümünden değiştirilebilir).
  Takip oranı gerçek temerrüt oranının yerine kullanılan bir varsayımdır; Türkiye için doğrulanmış bir temerrüt oranı yoktur.
- **Kaymanın kapsamı:** Düzeltme yalnızca taban oranını ele alır; özellik dağılımı ve özellik-temerrüt ilişkisinin Türkiye'de de
  aynı olduğu varsayımı doğrulanamaz. Dış doğrulama olarak ikinci bir veri setiyle (Give Me Some Credit) karşılaştırma yapıldı, bkz. "Dış doğrulama" bölümü.
- **Banka modülü:** Model riski bankadan bağımsızdır; bankalar yalnızca yayımlanan şartlar ve referans faiz bakımından ayrışır.
  Bu nedenle modül "onay şansı" değil, **ön uygunluk ve maliyet karşılaştırması** olarak sunulur.
- **Ödeme oranı etkisi tekdüze değil:** Gecikmesi olmayan profillerde model, ekstrenin tamamını ödeyene bir kısmını ödeyenden
  yaklaşık 1 puana kadar daha yüksek risk verebiliyor. Asistan senaryolarında 1 puandan küçük değişiklikler "belirgin değişmez" sayılır.
- **Zaman doğrulaması:** Veri yalnızca 6 aylık bir dönemi kapsadığı için zamansal (out-of-time) doğrulama yapılamamaktadır.

## Ek özellik denemesi (ablasyon)

Gecikme ve ödeme davranışını zenginleştirmek için altı aday özellik temel 6 özelliğe tek tek eklenmiştir
(`python src/ozellik_deneyi.py`, sonuçlar: `reports/ozellik_deneyi.md`; eğitim verisinde eşleştirilmiş 5 katlı CV).

- Tam ödenen ay sayısı, asgari ödenen ay sayısı, gecikme şiddeti, son 3 ay gecikmesi ve ödeme/limit oranı pratik bir kazanç
  sağlamamıştır (ΔROC-AUC en fazla +0.001).
- Fatura trendi (son ekstre ile 6 ay önceki ekstre farkının limite oranı) 5 katmanın 5'inde faydalıdır, ancak kazanç yalnızca
  yaklaşık +0.003 ROC-AUC'dir.
- **Karar:** Üretimdeki model değiştirilmemiştir. Kazanç küçüktür ve fatura trendi kullanıcıdan ek bir bilgi (6 ay önceki ekstre borcu)
  gerektirir; form sadeliği önceliklidir. Bu sonuç, mevcut gecikme özelliklerinin ilgili bilgiyi zaten taşıdığını gösterir.
