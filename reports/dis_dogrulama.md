# Dış Doğrulama: İkinci Veri Seti ile Karşılaştırma

Üretim tarihi: 2026-12-16. Üretimdeki model bu analizle değiştirilmemiştir. Kod: `src/dis_dogrulama.py`.

## 1. Veri setleri ve ortak özellik eşlemesi

| | UCI Default of Credit Card Clients | Give Me Some Credit (GMSC) |
|---|---|---|
| Kapsam | Tayvan, Nisan-Eylül 2005, kredi kartı | ABD, 2011 (Kaggle yarışması), bireysel kredi |
| Ham kayıt | 30000 | 150000 |
| Temizlik sonrası kayıt | 30000 | 149730 |
| Temerrüt oranı | 22.12% | 6.60% |
| Hedef tanımı | Bir sonraki ay temerrüt | 2 yıl içinde 90+ gün ciddi gecikme |

GMSC temizliği: gecikme sütunlarındaki 96/98 yer tutucu kodları nedeniyle 269 satır, yaşı 18'in altında olan 1 satır, eksik değerli 0 satır çıkarıldı.

| Ortak özellik | UCI tanımı | GMSC tanımı |
|---|---|---|
| limit_kullanim_orani | Ortalama fatura / limit (0-2) | Revolving utilization (0-2) |
| gecikme_sayisi | Son 6 ayda gecikilen ay sayısı | Son 2 yılda 30-59, 60-89 ve 90+ gün gecikme sayılarının toplamı (en fazla 6) |
| en_uzun_gecikme | En uzun gecikme (ay, en fazla 3) | 90+ gün: 3, 60-89 gün: 2, 30-59 gün: 1, yok: 0 |
| AGE | Yaş | Yaş |

`odeme_orani` ve `son_ay_gecikme` GMSC'de karşılığı olmadığı için ortak kümeye alınmadı.

## 2. Veri seti içinde performans (aynı model yapısı, %80/%20 ayrım, ortak 4 özellik)

| Senaryo | Eğitim | Değerlendirme | n | Temerrüt | ROC-AUC [%95 GA] | PR-AUC | KS | Brier / ECE | Taban oranı düzeltmeli Brier / ECE |
|---|---|---|---|---|---|---|---|---|---|
| İç | UCI | UCI test | 6000 | 22.1% | 0.7529 [0.7361, 0.7684] | 0.5057 | 0.3984 | 0.1433 / 0.0180 | - |
| İç | GMSC | GMSC test | 29946 | 6.6% | 0.8496 [0.8398, 0.8576] | 0.3773 | 0.5412 | 0.0495 / 0.0044 | - |

## 3. Aktarım: bir veri setinde eğitip diğerinde değerlendirme

| Senaryo | Eğitim | Değerlendirme | n | Temerrüt | ROC-AUC [%95 GA] | PR-AUC | KS | Brier / ECE | Taban oranı düzeltmeli Brier / ECE |
|---|---|---|---|---|---|---|---|---|---|
| Aktarım | UCI | GMSC (tümü) | 149730 | 6.6% | 0.7860 [0.7807, 0.7911] | 0.3155 | 0.4534 | 0.0645 / 0.1035 | 0.0539 / 0.0196 |
| Aktarım | GMSC | UCI (tümü) | 30000 | 22.1% | 0.7178 [0.7106, 0.7254] | 0.4608 | 0.3804 | 0.1588 / 0.1074 | 0.1561 / 0.0881 |

ROC-AUC kaybı (aktarım - iç): UCI→GMSC -0.0636, GMSC→UCI -0.0351.

Taban oranı düzeltmesi, hedef veri setinin gözlenen temerrüt oranı bilindiğinde logit kaydırmasıyla yapılır (üretimdeki Türkiye uyarlamasıyla aynı yöntem, `decision_support._kaydir_dizi`). Gerçek hayatta hedef oran bir varsayım olacağı için bu sütun bir üst sınırı gösterir.

## 4. Açıklama tutarlılığı (SHAP)

![SHAP karşılaştırması](dis_dogrulama_shap.png)

| Özellik | UCI pay (%) | GMSC pay (%) | UCI yön (Spearman) | GMSC yön (Spearman) | Yön aynı mı |
|---|---|---|---|---|---|
| Limit kullanım oranı | 14.1 | 30.1 | +0.30 | +0.89 | evet |
| Gecikme sayısı | 38.6 | 30.5 | +0.84 | +0.74 | evet |
| En uzun gecikme | 41.7 | 30.7 | +0.83 | +0.74 | evet |
| Yaş | 5.6 | 8.8 | +0.44 | -0.91 | hayır |

Sıralama uyumu: Kendall τ = 1.0, Spearman ρ = 1.0; en önemli özellik aynı. Yalnızca 4 özellik karşılaştırıldığı için bu korelasyonlar kaba bir göstergedir (olası değerler çok az).

Yön sütunu, özellik değeri arttıkça SHAP katkısının artıp artmadığını gösterir (+ ise değer arttıkça risk artar).

## 5. Sınırlılıklar

- İki veri seti farklı ülke, dönem, ürün ve hedef tanımına sahiptir; aktarım kaybı bu farkların bileşimidir, tek bir nedene bağlanamaz.
- `gecikme_sayisi` UCI'da ay sayısı, GMSC'de olay sayısıdır ve pencere uzunlukları farklıdır (6 ay / 2 yıl). Eşleme yaklaşıktır.
- Ortak küme yalnızca 4 özelliktir; üretimdeki 6 özellikli modelin sonuçlarıyla birebir karşılaştırılamaz.
- Hedef oran farkı (UCI ve GMSC) nedeniyle Brier skorları veri setleri arasında doğrudan karşılaştırılmamalıdır; ROC-AUC ve düzeltmeli sütunlar daha uygundur.
- Türkiye'ye ait birey bazlı açık bir veri seti bulunmadığı için bu analiz Türkiye'de doğruluk kanıtı değildir; yalnızca davranışsal ilişkinin iki bağımsız veri setinde tutarlı olup olmadığını sınar.
