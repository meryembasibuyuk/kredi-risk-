# Dış Veriler

- `findeks_bantlari.csv`: Findeks risk grupları (ikincil kaynaktan; Findeks'in resmi sayfasıyla doğrulanmalı).
- `bddk_vade_kurallari.csv`: Tutara göre azami ihtiyaç kredisi vadesi (125.000 TL'ye kadar 36, 250.000 TL'ye kadar 24, üstü 12 ay). Ziraat, İş Bankası ve Garanti BBVA sayfalarından alındı; BDDK metniyle teyit edilmeli.
- `banka_kriterleri.csv`: 13 banka için kamuya açık şartlar ve referans faiz. Her satırda kaynak URL ve erişim tarihi var.
  - `kaynak_durumu`: `resmi_site` (bankanın kendi sayfası), `ikincil_site` (karşılaştırma sitesi), `bulunamadi`.
  - Boş hücre = kaynakta yayımlanmamış. Bankalar asgari gelir ve borç/gelir eşiği yayımlamıyor (yalnızca Akbank %50 taksit/gelir sınırı belirtiyor).
  - `referans_faiz_yuzde`: karşılaştırma sitesindeki 50.000 TL / 24 ay tablosu. Ay/yıl belirtilmiyor, **aylık varsayıldı**. Günlük değişir; sunumdan önce güncelleyin.
- `bddk_takip_oranlari.csv`: BDDK takip oranları (kredi kartı, ihtiyaç kredisi, sektör; 2 Ekim 2026). Türkiye senaryosunun hedef temerrüt oranı. Haber sitesi aktarımı, resmi bültenle teyit edilmeli.
- `tbb_takip.csv`: TBB Risk Merkezi yasal takibe giren kişi sayıları (2026-07 ... 2026-10). Yalnızca bağlam.
- `ornek_profiller.csv`: SENTETİK Türk örnek profilleri (gerçek kişi değildir).
