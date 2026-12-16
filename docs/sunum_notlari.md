# Sunum Notları (Demo Akışı ve Olası Sorular)

## 0. Sunumdan önce (5 dk)
- Canlı uygulamayı **önceden aç** (QR kodun gittiği adres: `https://kredi-risk-xai.streamlit.app/`). Streamlit Cloud kullanılmayan uygulamayı uyutur;
  "Yes, get this app back up!" düğmesi çıkarsa bas ve ~30 sn bekle.
- Yedek: bilgisayarda `streamlit run app/app.py` (internet gerekmez, adres `http://localhost:8501`).

## 1. Tek cümlelik özet
Kredi riskini **açıklanabilir** şekilde tahmin eden, olasılık ve karar eşiklerini **güncel BDDK takip oranına göre Türkiye'ye uyarlayan** ve hangi bankada ön uygunluk olduğunu gösteren karar destek sistemi.

## 2. Demo akışı (yaklaşık 5 dk)
1. **Başvuru sekmesi, "Guvenli profil"** > Riski Hesapla. Sonuç: düşük risk, **Onayla**. Hedef popülasyonun varsayılan olarak Türkiye (kredi kartı, %5,70) olduğuna dikkat çek.
2. **"Riskli profil"** seç, "Son ayda gecikme" kaydırıcısını **3** yap > Riski Hesapla.
   - Türkiye ölçeğinde risk ≈ %33,5 ve karar **Manuel İnceleme**.
   - "🌍 Aynı profil, farklı popülasyon" bölümünü aç: aynı kişi Tayvan ölçeğinde ≈ %70 ve **Reddet**. Mesaj: *aynı kişi, popülasyonun temerrüt oranına göre farklı risk düzeyinde görünür; sıralaması değişmez.*
3. **Açıklama:** "🔬 Teknik detay" ve "Nasıl onay alırım?" bölümleri. Mesaj: karar kara kutu değil, hangi davranışın riski artırdığı görülebiliyor (SHAP/LIME).
4. **Bankalar sekmesi:** aylık taksit ve toplam geri ödeme grafikleri, şartları sağlayan bankalar.
5. **Model sekmesi:** ROC, karar bölgeleri ve kalibrasyon grafiği. **Türkiye sekmesi:** BDDK oranları ve duyarlılık analizi.

> Not: Türkiye modunda "Reddet" bölgesine (%50 ve üzeri) neredeyse hiç girilmez; bunun nedeni aşağıda (Soru 3). "Reddet" göstermek için hedef popülasyon olarak **Tayvan eğitim verisi** seç.

## 3. Akılda tutulacak sayılar
| Konu | Değer |
|---|---|
| Test ROC-AUC / KS | 0,764 / 0,408 (6.000 kişilik test, bir kez değerlendirildi) |
| Model karşılaştırması | RF ≈ XGBoost (fark anlamlı değil); Lojistik Regresyon ≈ 0,017 AUC düşük (anlamlı) |
| BDDK takip oranları (2 Ekim 2026) | Kredi kartı %5,70, ihtiyaç kredisi %6,75 |
| Onay eşiği | Tayvan ölçeği 0,20; Türkiye 0,16 (eğitim verisinde hesaplandı) |
| Dış doğrulama (GMSC, ABD) | UCI → GMSC ROC-AUC 0,786; kalibrasyon hatası (ECE) 0,104 → taban oranı düzeltmesiyle 0,020 |

## 4. Olası sorular ve kısa cevaplar
1. **Veriyi nereden aldın, güncel mi?** Ana veri UCI "Default of Credit Card Clients" (Tayvan, 2005, CC BY 4.0). Türkiye'de birey bazlı açık temerrüt verisi yok;
   BDDK ve TBB yalnızca toplu istatistik yayımlıyor. Bu yüzden davranışsal ilişki UCI'dan öğrenildi, **temerrüt düzeyi ve eşikler güncel BDDK oranına göre** uyarlandı.
   İkinci bir veri setiyle (Give Me Some Credit, ABD) dış doğrulama yapıldı.
2. **Türkiye için doğru mu?** Türkiye'de doğruluk kanıtı iddia etmiyoruz. Varsayım: özellik-temerrüt ilişkisi benzer. Bunu iki bağımsız veri setinde (Tayvan, ABD) sınadık;
   sıralama yeteneği aktarılıyor, kalibrasyon taban oranı düzeltmesiyle onarılıyor. Birey bazlı Türkiye verisi bulunursa model onunla yeniden eğitilmeli.
3. **Türkiye modunda neden neredeyse hiç "Reddet" yok?** Temerrüt oranı %5,7 olan bir popülasyonda kalibre olasılığın %50'yi geçmesi çok nadir.
   %50, "temerrüt etmesi daha olası" anlamına gelen bir eşik; bunun altında kalan riskli müşteriler insan incelemesine (Manuel İnceleme) gider. Reddet eşiği iş politikasıyla da belirlenebilir.
4. **BDDK oranı ile modelin hedefi aynı mı?** Hayır. BDDK takip oranı bir stok oranı (90+ gün gecikmiş alacak), modelin hedefi "bir sonraki ay temerrüt". Bu bir yaklaşık uyarlamadır; sınırlılıklar bölümünde belirtildi.
5. **Neden Random Forest?** Ağaç modelleri Lojistik Regresyon'dan anlamlı şekilde iyi; RF ile XGBoost ayırt edilemiyor. Kalibrasyon ve yorumlanabilirlik nedeniyle kalibre RF seçildi.
6. **Yaş ve cinsiyet gibi özellikler adil mi?** Cinsiyet, eğitim, medeni durum modelde **yok**. Yaş var ama en zayıf özellik (≈ %5,6 etki) ve dış doğrulamada yönü tutarsız çıktı. Gruplara göre onay ve hata oranları `reports/adalet_analizi.md` içinde.
7. **Gerçek bir bankada kullanılabilir mi?** Hayır, bu bir karar **destek** prototipidir. Gerçek kullanım için Türkiye verisiyle eğitim, hukuki/KVKK uyumu ve bağımsız doğrulama gerekir.

## 5. Dürüst sınırlılıklar (kendin söyle, jüri sormadan)
- Eğitim verisi 2005 Tayvan kredi kartı müşterileri; Türkiye'de ihtiyaç kredisi için doğrulanmış bir risk tahmini değil.
- BDDK oranları haber sitesi aktarımıyla alındı; resmi bültenle teyit edilmeli.
- Maliyet oranı (yanlış onay : yanlış red = 5:1) bir varsayımdır; uygulamanın Maliyet sekmesinden değiştirilebilir.
