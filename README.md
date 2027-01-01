# Açıklanabilir Yapay Zekâ Tabanlı Kredi Riski Tahmini ve Karar Destek Sistemi

## Proje Hakkında

Bu proje, makine öğrenmesi ve açıklanabilir yapay zekâ (Explainable Artificial Intelligence - XAI) yöntemlerini kullanarak kredi riskini tahmin eden ve model kararlarını açıklayan bir karar destek sistemi geliştirmeyi amaçlamaktadır.

Geliştirilen sistem, kredi başvurusunda bulunan kişilerin geri ödeme durumlarına ilişkin risk olasılığını tahmin eder ve bu tahminin hangi faktörlerden etkilendiğini açıklar.

Tahmin edilen risk olasılıkları, belirlenen risk eşikleri ve maliyet analizi doğrultusunda karar destek mekanizmasına aktarılır.

Projenin temel amacı, kredi risk değerlendirme süreçlerinde tahmin başarısının yanı sıra şeffaflık, yorumlanabilirlik ve güvenilirliği de sağlamaktır.

## Canlı Demo

Uygulamayı kurulum yapmadan tarayıcıda veya telefonda deneyebilirsin: **https://kredi-risk-xai.streamlit.app/**
(uygulama bir süre kullanılmazsa uyur, "Yes, get this app back up!" düğmesiyle açılır, yaklaşık 30 saniye sürer).

<p align="center"><img src="reports/poster/qr_kart.png" alt="Canlı demo ve GitHub QR kodları" width="520"></p>

Poster için baskı kalitesinde QR kodları `reports/poster/` altındadır; adres değişirse `python src/qr_uret.py --demo <yeni adres>` ile yeniden üretilir.
Sunum akışı ve olası sorular: `docs/sunum_notlari.md`.

## Projeye Özgü Arayüz: "Kredide yönünüzü bilin"

- **Risk Pusulası:** Risk olasılığını ve üç karar bölgesini ibreli bir kadranda gösterir; eşikler değişince bölgeler de değişir.
- **Karar Rotası:** Kararın geçtiği beş durağı (bilgiler → model → güvence kuralları → güven kontrolü → sonuç) açıkça gösterir;
  bir kural kararı değiştirdiyse hangi kuralın neyi neye çevirdiği görülür.
- **Rehber bölümü ve asistan:** Uygulama içi kullanım kılavuzu indirilebilir; asistan sorunun ilgili olduğu bölüme tek düğmeyle götürür.
- Logo ve pusula çizimleri kodla üretilir (`src/pusula.py`); hazır görsel kullanılmaz.

## Projenin Amaçları

- Kredi geri ödememe riskini tahmin edebilen makine öğrenmesi modelleri geliştirmek.
- Yorumlanabilir ve gelişmiş makine öğrenmesi algoritmalarını karşılaştırmak.
- Modellerin performansını uygun değerlendirme metrikleriyle analiz etmek.
- SHAP ve LIME yöntemleriyle model tahminlerini açıklamak.
- Bireysel kredi başvurularında risk tahminini etkileyen temel faktörleri belirlemek.
- Maliyet duyarlı bir karar destek mekanizması oluşturmak.
- Geliştirilen sistemi kullanıcı dostu bir arayüz üzerinden sunmak.

## Tasarım Gerekçesi: Neden Bu Veri ve Bu Yaklaşım?

**Soru:** Model Tayvan'daki kredi kartı temerrüdünü öğreniyor, banka modülü ise Türkiye'de ihtiyaç kredisi gösteriyor. Bu tutarlı mı?

**Cevap:** Model, bir kişinin *davranışsal* kredi riskini ölçer: kart limitinin ne kadarını kullandığı, borcunun ne kadarını ödediği,
kaç ay geciktiği. Bu davranışlar para biriminden bağımsız **oranlarla** ifade edildiği için (`src/features.py`) Türkiye'deki bir kullanıcının
kart bilgileriyle de aynı anlamı taşır. Türkiye'de bireysel kredi bazlı, kamuya açık bir temerrüt veri seti bulunmadığı için
eğitim verisi olarak lisansı ve kaynağı belgeli UCI veri seti kullanılmıştır (`docs/veri_kaynaklari.md`). Banka modülü ise riski bankaya
özgü *kamuya açık* şartlarla (yaş, belge, vade, taksit/gelir sınırı, faiz) birleştirir ve **onay tahmini değil, ön değerlendirme** üretir.
Sınırlılıklar gizlenmez: veri 2005 Tayvan'a aittir, ihtiyaç kredisi için doğrulanmamıştır, olasılıklar %22,1'lik eğitim taban oranına bağlıdır
(ayrıntı: `docs/model_notlari.md`). Bu nedenle çıktı bir karar değil, **karar destek** önerisidir.

## Sistem Akışı

```mermaid
flowchart LR
    A["UCI verisi<br/>(Tayvan, 2005, CC BY 4.0)"] --> B["Oransal özellikler<br/>(para birimine bağımsız)"]
    B --> C["Kalibre Random Forest<br/>(sigmoid / isotonic seçimi)"]
    D["BDDK takip oranı<br/>(kart %5,70 / ihtiyaç %6,75)"] --> E["Türkiye uyarlaması<br/>olasılık + eşik"]
    C --> E
    E --> F["Karar bölgeleri<br/>Onayla / Manuel / Reddet"]
    F --> G["SHAP + LIME + karşı-olgusal öneriler"]
    F --> H["Banka ön uygunluk<br/>(şartlar + referans faiz)"]
```

## Kullanılan Yöntemler

### 1. Veri Seti ve Keşifsel Veri Analizi

- Açık kaynaklı kredi risk veri setlerinin incelenmesi (seçilen veri: UCI, `data/raw/`, kaynak ve lisans: `data/raw/README.md`).
- Veri setinin yapısının ve değişkenlerinin analiz edilmesi.
- Eksik ve aykırı değerlerin incelenmesi.
- Keşifsel veri analizi (EDA) gerçekleştirilmesi.
- Verilerin makine öğrenmesi modellerine uygun şekilde hazırlanması.

### 2. Makine Öğrenmesi Modelleri

Üç algoritma 5 katlı çapraz doğrulama ile karşılaştırılmıştır (`reports/model_karsilastirma.md`):

- Lojistik Regresyon
- Random Forest
- XGBoost

Ağaç tabanlı modeller (Random Forest, XGBoost) arasındaki fark küçüktür (ROC-AUC 0.769 / 0.770) ve %95 bootstrap güven aralıklarında
birbirinden ayırt edilemez; Lojistik Regresyon ise (0.752) yaklaşık 0.017 daha düşüktür ve bu fark anlamlıdır. Uygulamada **kalibre edilmiş
Random Forest** kullanılır (yöntem sigmoid/isotonic arasından eğitim verisindeki Brier skoruna göre otomatik seçilir; şu an isotonic,
6 oransal özellik, `python src/train.py`). Gerekçe ve karşılaştırmalar `docs/model_notlari.md` ve `reports/model_karsilastirma.md` içindedir.

Modeller aşağıdaki performans metrikleri üzerinden değerlendirilmiştir:

- ROC-AUC
- PR-AUC
- KS İstatistiği
- Gini Katsayısı
- Precision ve Recall
- Karışıklık Matrisi
- Brier Skoru

### 3. Açıklanabilir Yapay Zekâ (XAI)

Model tahminlerinin anlaşılabilir ve yorumlanabilir olmasını sağlamak amacıyla aşağıdaki yöntemler kullanılır:

- SHAP (SHapley Additive exPlanations): yerel açıklama, uygulamada mevcut
- LIME (Local Interpretable Model-agnostic Explanations): yerel açıklama, uygulamada mevcut
- Medyan referanslı özellik etkisi ve sabit "ne farklı olsaydı?" senaryoları (hiç gecikme olmasaydı, borç ödenseydi, limit kullanımı yarıya inseydi): mevcut
- Global özellik önem analizi (SHAP özet grafiği, `reports/global_shap.png`): mevcut, uygulamada "Model hakkında" sekmesinde
- Kısıtlı (gerçekçi/uygulanabilir) karşı-olgusal arama (`src/oneri.py`): "Nasıl daha iyi bir karar alırım?" önerileri; yalnızca kart borcu ve ödeme oranı değiştirilir, gecikme geçmişi ve yaş sabit tutulur
- Sade Türkçe açıklama cümleleri (`src/metin.py`) ve "Kendin dene" kaydırıcıları

Bu yöntemlere ek olarak:

- **Güven ve belirsizlik katmanı** (`src/guven.py`, `docs/guven_katmani.md`): "bu sayıya ne kadar güvenebilirsin?" sorusunu sınıf koşullu konformal tahmin kümesi, benzer müşteri aralığı ve kapsam kontrolüyle yanıtlar.
- **Dış doğrulama** (`src/dis_dogrulama.py`, `reports/dis_dogrulama.md`): ikinci bir veri setiyle (Give Me Some Credit, ABD) iki yönlü aktarım. Veri lisans nedeniyle repoda yoktur; Kaggle'dan indirilip `data/raw/GiveMeSomeCredit/cs-training.csv` olarak konur.

### 4. Karar Destek Sistemi

Model tarafından hesaplanan risk olasılıkları, belirlenen eşik değerleri ve maliyet analizi doğrultusunda üç farklı karar kategorisine dönüştürülür:

Eşikler hedef popülasyona göre belirlenir: Tayvan ölçeğinde Onayla < 0.20, Reddet ≥ 0.50; Türkiye modunda (BDDK oranı) Onayla < 0.16, Reddet ≥ 0.50
(`models/model_metadata.json`). Karar, ayrıca bir güven seviyesiyle birleşir: düşük güvende otomatik karar yerine Manuel İnceleme önerilir.

- **Onay:** Düşük riskli başvurular.
- **Manuel İnceleme:** Orta seviyede risk taşıyan başvurular.
- **Red:** Yüksek riskli başvurular.

Sistem, verilen kararların arkasındaki temel faktörleri de kullanıcıya açıklar.

### 5. Uygulama Geliştirme

Sistem, Streamlit ile geliştirilmiş bir web arayüzü sunar (`streamlit run app/app.py`). Uygulamadaki özellikler:

- Tayvan ve Türkiye karşılaştırması: aynı profilin farklı popülasyonlarda riski ve kararı
- Banka karşılaştırmasında aylık taksit ve toplam geri ödeme grafikleri
- "Model hakkında" sekmesinde ROC eğrisi ve karar bölgelerinin gerçek temerrüt oranları; "Türkiye görünümü" sekmesinde duyarlılık analizi
- Kredi kartı ve kredi talebi bilgi formu (örnek sentetik profillerle)
- "⚖️ Karar Ver" düğmesi ve açıklanabilir özel durum kuralları (unutulan küçük borç, ağır gecikme, yüksek borç yükü, gelire göre yüksek kredi talebi; `src/ozel_durumlar.py`)
- 🎬 Tek tıkla demo senaryoları (düzenli ödeyen, sürekli geciken, küçük borcunu unutan, geliri yetmeyen)
- İsteğe bağlı kullanıcı girişi ve başvuru geçmişi (`src/kullanici.py`)
- ✉️ E-posta doğrulamalı kayıt ve parola yenileme (`src/eposta.py`): 6 haneli kod 10 dakika geçerlidir, 5 yanlış denemede düşer, gönderim sayısı sınırlıdır
- Adımlı form ve sekmeli sonuç ekranı; "100 kişiden kaçı" görseli ve müşteri sıralaması (`src/gorsel.py`)
- 💬 Asistana sor (sağ üstte açılır, `src/asistan.py`): Streamlit Secrets'ta `GEMINI_API_KEY` tanımlıysa Gemini ile, yoksa hazır cevaplarla çalışır
- 📸 Ekstre fotoğrafından form doldurma (Başvuru, Gemini anahtarı gerekir) ve 📋 kredi karnesi (sonuç bölümü), `src/yapay_zeka.py`
- 🏛️ Bankalar: İhtiyaç/Konut/Taşıt hesaplama, en uygun 3 teklif ve "Bana uygun mu?" ön uygunluk
- 🧮 İhtiyaç, konut ve taşıt kredisi hesaplama (yasal sınırlar, banka karşılaştırması, ödeme planı)
- 🎙️ Sesli soru (Gemini anahtarı gerekir) ve ⚙️ Diğer bölümünde canlı demo QR kodu
- Kredi koçu: riski en çok düşüren 3 görev ve ilerleme takibi (`src/koc.py`)
- Kredi sihirbazı: vadeye göre alınabilecek azami tutar ve taksit
- "Kaç ayda onay bölgesine girerim?" planı (`src/onay_plani.py`) ve risk geçmişi grafiği
- SHAP açıklaması ve kullanılan algoritmaların karşılaştırması
- Kredi geri ödememe (temerrüt) risk olasılığı ve karar önerisi
- Bireysel tahmin açıklamaları (SHAP, LIME, medyan referanslı etki)
- "Nasıl daha iyi bir karar alırım?" önerileri, sade Türkçe açıklama ve "Kendin dene" kaydırıcıları
- Sabit senaryolarla "ne farklı olsaydı?" analizi
- "Model hakkında" sekmesi: metrikler, global SHAP, kalibrasyon eğrisi
- Banka ön uygunluk ve maliyet karşılaştırması (onay tahmini değildir)
- Toplu tahmin (CSV), maliyet analizi, adalet analizi, Türkiye bağlam görünümü
- **Türkiye modu (varsayılan):** olasılık ve karar eşikleri güncel BDDK takip oranına (kredi kartı %5,70, ihtiyaç kredisi %6,75) göre uyarlanır;
  Tayvan oranı ve özel oran seçenekleri de vardır (`docs/model_notlari.md`, "Türkiye uyarlaması")

## Kullanılan Teknolojiler

| Kategori | Teknolojiler |
|---|---|
| Programlama Dili | Python |
| Veri İşleme | Pandas, NumPy |
| Makine Öğrenmesi | Scikit-learn, XGBoost |
| Açıklanabilir Yapay Zekâ | SHAP, LIME |
| Veri Görselleştirme | Matplotlib, Streamlit grafikleri |
| Uygulama Geliştirme | Streamlit |
| Model Kaydetme | Joblib |
| Versiyon Kontrolü | Git, GitHub |

## Proje Klasör Yapısı

| Klasör | İçerik |
|---|---|
| `app/` | Streamlit arayüzü (`app.py`) |
| `src/` | Özellik üretimi, eğitim, XAI, karar destek, banka modülü, analizler |
| `notebooks/` | `01` keşifsel analiz, `02` ön işleme, `03` güncel model; `eski/` ilk modelin arşivi |
| `data/raw/` | UCI ham veri (kaynak ve lisans: `data/raw/README.md`); `GiveMeSomeCredit/` repoda tutulmaz |
| `assets/` | Yazı tipleri (PDF rapor ve QR kartı için) |
| `data/external/` | Türkiye'ye özgü kamuya açık veriler (banka şartları, Findeks, BDDK vade, TBB) |
| `models/` | Güncel model ve `model_metadata.json` (eşikler, metrikler) |
| `reports/` | Model karşılaştırması, adalet, duyarlılık, güven ve dış doğrulama analizleri, grafikler; `poster/` altında QR kodlar |
| `docs/` | Veri kaynakları, model notları, güven katmanı, sunum notları, yol haritası |
| `tests/` | Birim testleri |

## Veri Seti

UCI Default of Credit Card Clients (Yeh, 2009; Tayvan, 2005; CC BY 4.0). Dosya `data/raw/UCI_Credit_Card.csv` olarak repoda bulunur. Türkiye'de birey bazlı açık bir temerrüt veri seti bulunmadığı için davranışsal ilişki UCI'dan öğrenilir; Türkiye'ye ait güncel veriler
(BDDK takip oranları, TBB Risk Merkezi, banka şartları ve faizleri, BDDK vade kuralları) temerrüt düzeyini, karar eşiklerini ve banka modülünü belirler.

Test sonuçları (6.000 kişi, bir kez değerlendirildi): ROC-AUC 0.7642, PR-AUC 0.5448, KS 0.4083, Gini 0.5283, Brier 0.1372.

**Önemli sınırlılık:** Model Tayvan'daki *kredi kartı* temerrüdünü öğrenmiştir; banka modülü ise Türkiye'de *ihtiyaç kredisi*
ön uygunluğunu gösterir. Olasılıklar %22,1'lik eğitim taban oranına bağlıdır. Ayrıntı: `docs/model_notlari.md`.

## Kurulum

Projenin yerel bilgisayarda çalıştırılması için aşağıdaki adımlar izlenebilir.

### 1. Repository'yi klonlama

```bash
git clone https://github.com/meryembasibuyuk/kredi-risk-.git
```

### 2. Proje dizinine geçme

```bash
cd kredi-risk-
```

### 3. Sanal ortam oluşturma

```bash
python -m venv venv
```

### 4. Sanal ortamı etkinleştirme

Windows:

```bash
venv\Scripts\activate
```

macOS / Linux:

```bash
source venv/bin/activate
```

### 5. Gerekli kütüphaneleri yükleme

```bash
pip install -r requirements.txt
```

Model eğitimi, notebook'lar, model karşılaştırması veya QR üretimi için geliştirme paketleri: `pip install -r requirements-dev.txt`.

### 6. Uygulamayı başlatma

Model ve ham veri repoda hazırdır; ek bir adım gerekmez:

```bash
streamlit run app/app.py
```

### E-posta doğrulamayı açma

Streamlit Cloud'da **Settings → Secrets** alanına (yerelde `.streamlit/secrets.toml` dosyasına) ekleyin:

```toml
EPOSTA_ADRES = "projeniz@gmail.com"
EPOSTA_SIFRE = "16 haneli Google uygulama şifresi"
```

Uygulama şifresi için Google hesabında 2 Adımlı Doğrulama açık olmalıdır. Bu iki değer yoksa kayıt e-posta istemeden çalışır.
Şifreyi koda ya da GitHub'a yazmayın.

## API

Aynı model ve kurallar REST API olarak da çalışır (mobil uygulama için temel):

```bash
pip install -r requirements-api.txt
uvicorn api.main:app --reload
```

`http://127.0.0.1:8000/docs` adresinden denenebilir. Mimari: [docs/mimari.md](docs/mimari.md).

## Proje Geliştirme Durumu

- [x] GitHub repository oluşturulması
- [x] Python çalışma ortamının hazırlanması
- [x] Veri setinin seçilmesi ve temin edilmesi (`docs/veri_kaynaklari.md`)
- [x] Keşifsel veri analizi (`notebooks/01_veri_kesifsel_analiz.ipynb`)
- [x] Veri ön işleme (`notebooks/02_veri_on_isleme.ipynb`, `src/features.py`)
- [x] Makine öğrenmesi modellerinin geliştirilmesi (`src/train.py`, `src/model_karsilastirma.py`)
- [x] Model performanslarının değerlendirilmesi
- [x] SHAP ve LIME analizleri (`src/xai.py`)
- [x] Maliyet duyarlı karar destek sisteminin oluşturulması (`src/decision_support.py`)
- [x] Adillik analizi (`reports/adalet_analizi.md`)
- [x] Ek özellik ablasyonu (`src/ozellik_deneyi.py`, `reports/ozellik_deneyi.md`)
- [x] Streamlit uygulamasının geliştirilmesi
- [x] Kısıtlı karşı-olgusal açıklama araması (`src/oneri.py`)
- [x] Global SHAP özet grafiği ve kalibrasyon eğrisi (`src/model_gorselleri.py`)
- [x] Model karşılaştırmasında bootstrap güven aralıkları (`reports/model_karsilastirma.md`)
- [x] Türkiye uyarlaması: BDDK takip oranına göre olasılık ve eşik (`docs/model_notlari.md`)
- [x] Hedef oran duyarlılık analizi (`reports/duyarlilik_analizi.md`)
- [x] Dış doğrulama: Give Me Some Credit (ABD, 2011) ile çapraz değerlendirme (`reports/dis_dogrulama.md`). Türkiye'de birey bazlı açık veri bulunmuyor
- [x] Notebook'lar güncel modele göre düzenlendi ve çıktılarıyla kaydedildi
- [ ] Final raporu ve sunumun hazırlanması

## Etik İlkeler ve Sınırlılıklar

Kredi risk tahmini, bireylerin finansal durumlarını etkileyebilecek önemli bir uygulama alanıdır. Bu nedenle model şeffaflığı, adillik ve sorumlu yapay zekâ kullanımı proje kapsamında dikkate alınmıştır.

Proje akademik ve eğitim amaçlı geliştirilmektedir. Üretilen tahminler ve karar önerileri gerçek kredi değerlendirme süreçlerinde doğrudan kullanılmak üzere tasarlanmamıştır.

Veri setinden kaynaklanabilecek yanlılıklar, model sınırlılıkları ve adillik konuları `reports/adalet_analizi.md` ve `docs/model_notlari.md` içinde değerlendirilmiştir.

## Proje Ekibi

- Merve Başıbüyük
- Meryem Başıbüyük



## Diğer Komutlar

```bash
python src/train.py              # modeli eğitir, models/ altına yazar
streamlit run app/app.py         # uygulamayı başlatır
python src/adalet_analizi.py     # reports/adalet_analizi.md üretir
python src/model_gorselleri.py   # global SHAP, kalibrasyon, ROC ve karar bölgeleri grafiklerini üretir (reports/)
python src/duyarlilik.py         # hedef temerrüt oranı duyarlılık analizi (reports/duyarlilik_analizi.*)
python src/model_karsilastirma.py # model karşılaştırması ve bootstrap güven aralıkları
python src/dis_dogrulama.py      # dış doğrulama (data/raw/GiveMeSomeCredit/cs-training.csv gerekir)
python src/qr_uret.py            # poster için QR kodlar (reports/poster/)
python -m unittest discover -s tests
```
