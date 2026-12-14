# Güven ve Belirsizlik Analizi

Bu rapor `python src/guven_analizi.py` ile üretilir. Konformal eşikler ve kapsam sınırları yalnızca **eğitim verisinden** (out-of-fold olasılıklar) gelir; aşağıdaki tüm sonuçlar **hiç görülmemiş 6.000 kişilik test verisinde** ölçülmüştür.

## 1. Yöntem (özet)

- **Konformal tahmin kümesi (sınıf koşullu):** her sınıf için ayrı eşik. Küme `{0}`, `{1}` veya `{0,1}` olur. Garanti: gerçek sınıf, her sınıf için ayrı ayrı en az 1-α olasılıkla kümede (değiş-tokuş edilebilirlik varsayımıyla).
- **Benzer müşterilerde gözlenen oran:** olasılığı en yakın 1000 eğitim müşterisinin gerçek temerrüt oranı ve Wilson %95 aralığı.
- **Kapsam kontrolü:** özellik aralıkları + Isolation Forest. Eğitim verisinde olmayan bölgeler (ör. 18-20 yaş) işaretlenir.

## 2. Kapsama gerçekten tutuyor mu? (test verisi)

| Hedef güven | Temerrüt etmeyenlerde kapsama | Temerrüt edenlerde kapsama | Net `{0}` | Net `{1}` | Belirsiz `{0,1}` |
|---|---|---|---|---|---|
| %95 | %94,2 | %95,1 | %15,4 | %13,0 | %71,7 |
| %90 | %89,7 | %90,5 | %27,5 | %18,5 | %54,0 |
| %80 | %80,3 | %80,9 | %45,1 | %28,7 | %26,2 |

%90 güvende küme tek elemanlıysa gerçek temerrüt oranı: net `{0}` → %7,6, net `{1}` → %56,8; model kararsızsa `{0,1}` → %17,6 (test genelinde %22,1).

## 3. Güven seviyeleri (%90 güven)

| Güven seviyesi | Kural | Müşteri payı |
|---|---|---|
| Yüksek | Net tek sonuçlu küme ve profil eğitim kapsamında | %43,6 |
| Orta | Net küme ama sınırda profil, ya da model kararsız ama profil kapsamda | %56,1 |
| Düşük | Profil eğitim aralığı dışında, ya da hem kararsız hem sınırda | %0,2 |

Güven seviyesi riskin yüksek ya da düşük olduğunu değil, **modelin o başvuruda ne kadar emin olduğunu** gösterir; net `{1}` kümesi de 'yüksek güven' alabilir. Test verisi eğitimle aynı dağılımdan geldiği için 'Düşük' payı çok küçüktür; asıl işlevi Türkiye gibi farklı bir popülasyondan gelen profilleri yakalamaktır (bölüm 6).

| Tahmin kümesi | Müşteri payı | Gerçek temerrüt oranı | Küme tahmini doğru çıktı mı? |
|---|---|---|---|
| Net: temerrüt beklenmiyor | %27,5 | %7,6 | %92,4 |
| Belirsiz: model iki sonuç arasında kararsız | %54,0 | %17,6 | tek tahmin yok |
| Net: temerrüt bekleniyor | %18,5 | %56,8 | %56,8 |

Kapsam kontrolü (test): Uygun %97,4, Sınırda %2,6, Dışında %0,0.

**Onayla** kararı verilen müşteriler içinde, küme de net `{0}` olanların temerrüt oranı %7,6 (1652 kişi); küme belirsiz olanların oranı %15,1 (2421 kişi). Yani aynı kararın içinde bile belirsizlik, riski ayırt eden ek bir bilgi taşır.

## 4. Türkiye senaryosu: neden sınıf koşullu konformal?

Türkiye'de temerrüt oranı (BDDK kart takip oranı) %5,70, Tayvan eğitim verisinde %22,1. Test örneği Türkiye sınıf payına göre ağırlıklandırıldı (yalnızca sınıf payı değişir, p(x|y) aynı varsayılır).

| Yöntem (%90 hedef) | Temerrüt etmeyenlerde | Temerrüt edenlerde | Genel (Tayvan payı) | Genel (Türkiye payı) |
|---|---|---|---|---|
| Standart konformal (tek eşik) | %99,2 | %55,8 | %89,6 | %96,7 |
| **Sınıf koşullu (kullanılan)** | %89,7 | %90,5 | %89,9 | %89,8 |

Standart yöntemde garanti yalnızca *genel* kapsama içindir; kritik hata olan temerrüt edeni kaçırma oranı sınıf payına bağlı kalır. Sınıf koşullu yöntemde temerrüt edenler için kapsama sınıf payından bağımsız olarak hedefe yakındır. Bu, **yalnızca sınıf payı kayması** için geçerlidir; özellik dağılımı da kayarsa (kovaryat kayması) garanti verilmez, bunun için kapsam kontrolü vardır.

## 5. Olasılık aralığı: benzer müşterilerde gözlenen oran

Her dilimin medyan olasılığı için eğitim (OOF) verisinden hesaplanan aralık ve test verisindeki gerçek oran:

| Medyan model olasılığı | Eğitimde benzer müşteri oranı | %95 aralık | Testte gerçek oran | Aralık içinde? |
|---|---|---|---|---|
| %7,1 | %6,9 | %5,5 - %8,6 | %7,0 | evet |
| %8,3 | %8,1 | %6,6 - %10,0 | %7,4 | evet |
| %9,7 | %9,7 | %8,0 - %11,7 | %9,0 | evet |
| %11,4 | %13,4 | %11,4 - %15,7 | %12,5 | evet |
| %13,3 | %14,2 | %12,2 - %16,5 | %15,6 | evet |
| %14,9 | %14,4 | %12,4 - %16,7 | %17,8 | hayır |
| %16,3 | %15,3 | %13,2 - %17,7 | %16,8 | evet |
| %25,4 | %26,8 | %24,1 - %29,6 | %25,0 | evet |
| %40,3 | %40,4 | %37,4 - %43,5 | %41,2 | evet |
| %70,3 | %71,7 | %68,8 - %74,4 | %69,8 | evet |

9/10 dilimde test oranı aralığın içinde. Uç dilimlerde pencere asimetrik olabileceğinden aralık merkeze doğru kayabilir.

## 6. Türkiye örnek profilleri (sentetik) ve 18 yaş sınaması

| Profil | Yaş | Ham olasılık | Tahmin kümesi | Kapsam | Güven | Model kararı | Güvenli karar |
|---|---|---|---|---|---|---|---|
| Yeni mezun | 24 | %9,0 | Net: temerrüt beklenmiyor | Uygun | Yüksek | Onayla | Onayla |
| Ozel sektor calisani | 32 | %26,1 | Belirsiz: model iki sonuç arasında kararsız | Uygun | Orta | Manuel İnceleme | Manuel İnceleme |
| Emekli | 64 | %8,3 | Net: temerrüt beklenmiyor | Uygun | Yüksek | Onayla | Onayla |
| Serbest meslek | 38 | %20,1 | Belirsiz: model iki sonuç arasında kararsız | Uygun | Orta | Manuel İnceleme | Manuel İnceleme |
| Guvenli profil | 35 | %9,7 | Net: temerrüt beklenmiyor | Uygun | Yüksek | Onayla | Onayla |
| *18 yaşında, düşük borçlu (sınama)* | 18 | %11,8 | Belirsiz: model iki sonuç arasında kararsız | Dışında | Düşük | Onayla | Manuel İnceleme |

18 yaş uyarısı: Yaş = 18: eğitim verisinin aralığı dışında (21-75); model bu bölgede öğrenmedi. Türkiye'de kredi kartı başvurusu 18 yaşından yapılabildiği için bu uyarı, modelin Tayvan verisinden gelen gerçek bir sınırlılığını gösterir.

## 7. Sınırlılıklar

- Konformal garanti **değiş-tokuş edilebilirlik** varsayar; test verisi eğitimle aynı kaynaktan (UCI, Tayvan 2005) geldiği için burada doğrulanabiliyor. Türkiye için aynı garantinin geçerli olduğu, **Türkiye verisi olmadan kanıtlanamaz**; yalnızca sınıf payı kayması durumunda korunduğu gösterildi.
- Eşikler, tam eğitim verisiyle eğitilen nihai modelden değil, 5 katlı OOF tahminlerinden kalibre edilir (standart çapraz konformal yaklaşımı). Test kapsamasının hedefe yakın çıkması bunun pratikte sorun yaratmadığını gösteriyor.
- Kapsama **ortalama** garantidir: her bir müşteri için ayrı ayrı garanti değildir.
- Kapsam kontrolü bir eşik tabanlı uyarıdır; modelin dışarıda ne kadar yanıldığını ölçmez.
- Bu katman modelin doğruluğunu artırmaz; doğruluğun nerede güvenilir olduğunu gösterir.
