# Güven ve Belirsizlik Katmanı

Model "%18 risk" der; bu katman "bu sayıya ne kadar güvenebilirsin?" sorusunu yanıtlar.
Kod: `src/guven.py`, arayüz kartı: `src/guven_arayuz.py`, doğrulama: `python src/guven_analizi.py` → `reports/guven_analizi.md` ve `.png`, testler: `tests/test_guven.py`.

## Üç bileşen

| Bileşen | Soru | Yöntem |
|---|---|---|
| Tahmin kümesi | Model bu başvuruda emin mi? | Sınıf koşullu (Mondrian) split conformal. Küme `{0}`, `{1}` veya `{0,1}` |
| Benzer müşteri aralığı | Bu olasılığın etrafındaki belirsizlik ne kadar? | Olasılığı en yakın 1000 eğitim müşterisinin gerçek temerrüt oranı + Wilson %95 aralığı |
| Kapsam kontrolü | Bu profil eğitim verisine benziyor mu? | Özellik min/maks + %0,1-%99,9 bandı + Isolation Forest |

Bunlar `Yüksek / Orta / Düşük` güven seviyesine birleşir. Düşük güvende otomatik onay ya da ret yerine
**Manuel İnceleme** önerilir (`guvenli_karar`, "reject option").

## Ana bulgular (test verisi, %90 güven)

- Kapsama hedefe oturuyor: temerrüt etmeyenlerde %89,7, temerrüt edenlerde %90,5.
- Net `{0}` kümesinde gerçek temerrüt %7,6, belirsiz kümede %17,6, net `{1}` kümesinde %56,8.
- Türkiye sınıf payında (%5,70) standart konformal temerrüt edenlerin yalnızca %55,8'ini kapsar; sınıf koşullu yöntem %90,5'ini kapsar.
- 18 yaş girdisi "eğitim aralığı dışında" olarak yakalanır (UCI'de en küçük yaş 21); karar Manuel İncelemeye çekilir.

## app.py'ye ekleme (iki yer)

1. Dosyanın başındaki import'lara:
```python
from guven import guvenli_karar
from guven_arayuz import guven_karti
```
2. Başvuru sekmesinde, `ham_risk` ve `girdi` hesaplandıktan sonra, kararın gösterildiği yerde:
```python
guven = guven_karti(girdi, ham_risk, hedef_oran / 100 if uyarlandi else None)
karar, guven_notu = guvenli_karar(karar, guven.guven_seviyesi)   # "karar", mevcut karar_ver sonucu
if guven_notu:
    st.info(guven_notu)
```
`hedef_oran` ve `uyarlandi` değişken adları sende farklıysa, Türkiye modunda hedef oranı (0-1 arası), diğer modlarda `None` verin.
Toplu tahmin sekmesine tablo olarak eklemek için: `katman_yukle().toplu(oransal_ozellikler(toplu), toplu["Risk"])`.

## Sınırlılıklar

- Konformal garanti değiş-tokuş edilebilirlik varsayar; Türkiye için bu, Türkiye verisi olmadan doğrulanamaz.
  Yalnızca **sınıf payı kayması** (Tayvan %22 → Türkiye %5,7) durumunda korunduğu gösterildi; özellik dağılımı kayarsa kapsam kontrolü uyarır, garanti vermez.
- Kapsama ortalama bir garantidir, her birey için ayrı ayrı değildir.
- Eşikler OOF tahminlerinden kalibre edilir, nihai model tüm eğitim verisiyle eğitilir (standart çapraz konformal yaklaşımı); test kapsaması hedefe yakın çıkmıştır.
- Bu katman doğruluğu artırmaz, doğruluğun nerede güvenilir olduğunu gösterir.
