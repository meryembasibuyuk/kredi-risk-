# Final Raporu Taslağı

Bu dosya bölüm planı ve her bölümde kullanılacak doğrulanmış bilgileri verir; metni kendi cümlelerinizle yazın.
Okulunuzun rapor şablonu ve yapay zekâ kullanım kuralı önceliklidir.

## 1. Giriş
- Sorun: kredi kararlarının nedeni başvurana çoğu zaman açıklanmaz.
- Amaç: temerrüt riskini tahmin eden ve nedenini gösteren bir karar destek prototipi.
- Kapsam dışı: gerçek banka kararı.

## 2. İlgili çalışmalar
- Kaynakları kendiniz okuyup ekleyin: UCI verisini tanıtan Yeh ve Lien (2009), SHAP (Lundberg ve Lee, 2017), LIME (Ribeiro ve ark., 2016).

## 3. Veri
- UCI Default of Credit Card Clients: Tayvan, 2005, 30.000 kayıt, CC BY 4.0.
- Türkiye'de birey bazlı açık veri bulunamadı (`veri_kaynaklari.md`).
- Para biriminden bağımsız 6 özellik (`src/features.py`).

## 4. Yöntem
- Lojistik Regresyon, Random Forest, XGBoost; 5 katlı çapraz doğrulama.
- Olasılık kalibrasyonu; BDDK takip oranına göre taban oran uyarlaması.
- Eşik: yanlış onay, yanlış redden 5 kat pahalı varsayımı.
- SHAP ve LIME; konformal tahmin kümesi; açık özel durum kuralları.

## 5. Sistem tasarımı
- Şema ve tasarım kararları: `mimari.md`. Web arayüzü, REST API, otomatik testler.
- Dil modeli (Gemini) riski hesaplamaz; anlatır, ekstre görselini ve sesli soruyu okur.

## 6. Bulgular
- Çapraz doğrulama ROC-AUC: Lojistik 0.752, Random Forest 0.769, XGBoost 0.770.
- Test (6.000 kişi): ROC-AUC 0.764, PR-AUC 0.545, KS 0.408, Gini 0.528, Brier 0.137.
- Adalet analizi: `../reports/adalet_analizi.md`. Dış doğrulama: `../reports/dis_dogrulama.md`.

## 7. Hata analizi ve sınırlılıklar
- Gecikmesi olmayanlarda temerrütlerin yaklaşık %6'sı yakalanıyor; gecikmesi olanlarda ödeyenlerin yaklaşık %91'i riskli işaretleniyor.
- Türkiye modunda Reddet çok seyrek (ret eşiği 0.50 iken ağırlıklı yaklaşık %0,3).
- Model Türkiye verisiyle doğrulanmadı; uyarlama, davranış ve temerrüt ilişkisinin benzer olduğunu varsayar.

| Ret eşiği (Türkiye modu) | Reddedilen pay | O bölgede temerrüt oranı |
|---|---|---|
| 0.50 (mevcut) | %0,3 | %59 |
| 0.40 | %1,1 | %48 |
| 0.35 | %1,8 | %45 |
| 0.30 | %4,0 | %37 |
| 0.25 | %5,1 | %34 |

Tablo test verisinde, hedef taban orana göre ağırlıklandırılarak hesaplanmıştır (keşif amaçlı; eşik test verisinde seçilmemelidir).

## 8. Sonuç ve gelecek çalışma
- Türkiye verisiyle yeniden eğitim, ek özellikler (gelir, daha uzun geçmiş), kalıcı veritabanı, mobil uygulama.
