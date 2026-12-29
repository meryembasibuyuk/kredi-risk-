"""Kullanım kılavuzunun metni. Ekrandaki "📖 Rehber" bölümü ve indirilen dosya buradan üretilir."""

GIRIS = ("Kredi Pusulası, kredi başvurusu yapmadan önce riskinizi ve bunun nedenini görmeniz için hazırlanmış bir "
         "bitirme projesi prototipidir. Banka değildir, onay vermez.")

# (başlık, metin) - her biri ekranda açılır bir kutudur
BOLUMLER = [
    ("🚀 3 adımda ilk sonuç",
     "1. **Başvuru** bölümünde bilgilerinizi girin. Hızlıca görmek için **Tek tıkla dene** örneklerinden birine basın.\n"
     "2. **⚖️ Karar Ver** düğmesine basın.\n"
     "3. Aşağı kaydırın: Risk Pusulası, Karar Rotası, nedenler ve öneriler orada."),
    ("📝 Hangi bilgiyi nereden bulurum?",
     "- **Kart limiti, dönem borcu, ödenen tutar:** kredi kartı ekstrenizde yazar.\n"
     "- **Gecikme:** son 6 ayda son ödeme tarihini kaçırdığınız aylar. Hiç kaçırmadıysanız 0.\n"
     "- **Gelir:** aylık net geliriniz.\n"
     "- **Findeks notu:** biliyorsanız yazın, bilmiyorsanız 0 bırakın.\n"
     "- İsterseniz **ekstre fotoğrafı** yükleyin; yapay zekâ alanları okur, siz kontrol edersiniz."),
    ("🧭 Risk Pusulası ve Karar Rotası nasıl okunur?",
     "- İbre, ödemede temerrüde düşme olasılığını gösterir. Sağa gittikçe risk artar.\n"
     "- 🟢 Yeşil bölge: **Onayla**. 🟡 Sarı: **Manuel İnceleme** (bir uzman bakmalı). 🔴 Kırmızı: **Reddet**.\n"
     "- **Karar Rotası** sonucun hangi adımlardan geçtiğini gösterir. Bir kural kararı değiştirdiyse 3. durakta yazar."),
    ("🔎 Sonuç ekranındaki bölümler",
     "- **Neden?** Riskinizi artıran ve azaltan bilgiler (SHAP).\n"
     "- **Ne yapmalıyım?** Riski düşürecek görevler ve öneriler.\n"
     "- **Karne:** tek sayfalık özet.\n"
     "- **Kart kuralları:** asgari ödeme gibi Türkiye'deki kurallar.\n"
     "- **Dene:** değerleri değiştirip sonucun nasıl oynadığını görün.\n"
     "- **Detay:** teknik bilgiler ve PDF raporu."),
    ("🏛️ Bankalar bölümü",
     "- **Kredi hesapla:** tutar ve vade seçin, taksiti ve toplam ödemeyi görün.\n"
     "- **Bana uygun mu?** Sonucunuza göre banka koşullarını karşılaştırır.\n"
     "- Faizler tarihli referans değerlerdir; kesin teklifi bankadan alın."),
    ("🤖 Asistan",
     "Sağ üstteki **Asistana sor** düğmesine basın. Örnek sorular:\n"
     "- *Neden bu sonuç çıktı?*\n- *Her ay 8000 TL ödersem ne olur?*\n- *Konut kredisinde ne kadar çekerim?*\n"
     "- *Karar Rotası nedir?*\n\n"
     "Sesli de sorabilirsiniz: kaydedin, yazıya dökülen metni kontrol edip **Gönder**'e basın. "
     "**Basit anlat** açıkken cevaplar terimsiz olur."),
    ("🔒 Bilgilerim ne oluyor?",
     "- Giriş yapmadan kullanırsanız girdiğiniz bilgiler hesabınıza kaydedilmez.\n"
     "- Giriş yaparsanız yalnızca zaman, risk, karar, istenen tutar ve vade geçmişe yazılır. Parola özet olarak saklanır.\n"
     "- Yapay zekâ özellikleri kullanıldığında sorunuz, sonuç özeti, ses kaydı ya da ekstre görseli **Google Gemini**'ye "
     "gönderilir. Ad, kimlik numarası ve kart numarası paylaşmayın.\n"
     "- Geçmişinizi ya da hesabınızı **Giriş** penceresinden silebilirsiniz."),
    ("📚 Sözlük",
     "- **Temerrüt:** borcun zamanında ödenememesi.\n"
     "- **Limit kullanımı:** kart borcunun limite oranı.\n"
     "- **Ödeme oranı:** borcun ne kadarını ödediğiniz.\n"
     "- **SHAP:** her bilginin sonuca ne kadar etki ettiğini gösteren yöntem.\n"
     "- **BDDK takip oranı:** bankalarda geri ödenmeyip takibe düşen kredilerin payı."),
]


def metin() -> str:
    """İndirilebilir kılavuz (Markdown)."""
    return "# Kredi Pusulası Kullanım Kılavuzu\n\n" + GIRIS + "\n\n" + "\n\n".join(
        f"## {baslik}\n\n{govde}" for baslik, govde in BOLUMLER) + "\n"
