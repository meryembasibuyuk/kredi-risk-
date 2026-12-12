# Duyarlılık Analizi: Hedef Temerrüt Oranı

Hedef oran bilinmediğinde sonucun ne kadar değiştiğini gösterir. Eşik eğitim verisinin out-of-fold tahminlerinde, bölge payları ve temerrüt oranları test kümesinde hedef orana göre ağırlıklandırılarak hesaplanır.

| Hedef oran (%) | Onay eşiği | Onayla payı | Onayla temerrüt | Manuel İnceleme payı | Manuel İnceleme temerrüt | Reddet payı | Reddet temerrüt |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3.0 | 0.16 | 96.0% | 2.2% | 4.0% | 21.1% | 0.0% | 100.0% |
| 4.0 | 0.16 | 94.7% | 2.8% | 5.3% | 23.7% | 0.1% | 77.9% |
| 5.0 | 0.19 | 94.3% | 3.5% | 5.6% | 27.9% | 0.1% | 83.8% |
| 5.7 | 0.16 | 92.3% | 3.8% | 7.4% | 27.0% | 0.3% | 59.3% |
| 6.75 | 0.16 | 90.8% | 4.4% | 8.6% | 27.5% | 0.6% | 58.2% |
| 8.0 | 0.18 | 90.4% | 5.3% | 8.5% | 30.2% | 1.2% | 57.6% |
| 10.0 | 0.18 | 86.9% | 6.3% | 10.8% | 29.1% | 2.4% | 59.9% |
| 12.0 | 0.16 | 82.7% | 7.0% | 11.9% | 26.8% | 5.4% | 56.3% |
| 15.0 | 0.17 | 74.2% | 8.0% | 18.4% | 25.0% | 7.5% | 60.0% |

BDDK referansları: kredi kartı %5.70, ihtiyaç kredisi %6.75.

Okuma notları: (1) Onay eşiği hedef orandan neredeyse bağımsızdır (0.16-0.19); çünkü olasılık ve sınıf ağırlıkları birlikte kayar ve kalibre olasılıkta 5:1 maliyetle teorik eşik 1/6'dır. (2) Hedef oran asıl olarak bölge paylarını değiştirir: oran arttıkça Manuel İnceleme ve Reddet bölgeleri büyür. (3) Düşük oranlarda Reddet bölgesi çok az kişi içerdiği için o bölgenin temerrüt oranı gürültülüdür (örneğin %3'te %100) ve yorumlanmamalıdır.
