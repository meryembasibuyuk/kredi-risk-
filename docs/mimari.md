# Sistem Mimarisi

```mermaid
flowchart LR
  subgraph Arayüzler
    A[Streamlit web uygulaması<br/>app/app.py]
    B[REST API<br/>api/main.py]
  end
  subgraph Çekirdek["Çekirdek kütüphane (src/)"]
    C[features: oransal özellikler]
    D[decision_support: uyarlama ve eşik]
    E[ozel_durumlar: kurallar]
    F[xai: SHAP ve LIME]
    G[guven: belirsizlik]
    H[bank_matching ve turkiye_kurallari]
  end
  M[(Kalibre Random Forest<br/>models/)]
  V[(UCI verisi ve BDDK / banka CSV'leri<br/>data/)]
  L[Google Gemini]
  A --> C --> M --> D --> E
  B --> C
  A --> F
  B --> F
  A --> G
  A --> H
  H --> V
  D --> V
  A -. asistan, karne, ekstre ve ses .-> L
```

## Tasarım kararları

| Karar | Gerekçe |
|---|---|
| Arayüz ve API aynı `src/` kodunu kullanır | Aynı girdi iki yerde de aynı sonucu verir; `tests/test_api.py` bunu denetler. |
| Özellikler tutar değil oran | Para biriminden bağımsızdır; Tayvan verisinden Türkiye'ye taşınabilir. |
| Olasılık kalibre edilir, taban orana göre uyarlanır | "Risk %8" ifadesinin sayısal bir anlamı olur. |
| Risk rakamını dil modeli üretmez | Gemini yalnızca anlatır ve okur; hesap tekrarlanabilir kalır. |
| Kurallar modelden ayrı | Özel durum kuralı modeli değiştirmeden denetlenebilir. |

## Bilinen sınırlar

- Model 2005 Tayvan verisiyle eğitildi; Türkiye'de doğrulanmadı.
- Model ağırlıklı olarak gecikme geçmişine dayanır: gecikmesi olmayanlarda temerrütleri büyük ölçüde kaçırır (🔍 Model → hata analizi).
- API'de yalnızca isteğe bağlı tek anahtar (`API_ANAHTARI`) var; kullanıcı bazlı yetki ve istek sınırlaması yok.
- Kullanıcı veritabanı yerel SQLite; bulut demosunda yeniden başlatmada silinebilir.
