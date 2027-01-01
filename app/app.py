import base64
import os
import sys

import joblib
import streamlit as st

# src/ klasöründeki ortak kodu kullan (eğitim ve tahmin aynı özellikleri üretir)
KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(KOK, "src"))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import analiz  # noqa: E402
import asistan  # noqa: E402
import bank_matching  # noqa: E402
import gorsel  # noqa: E402
import hata_analizi  # noqa: E402
import koc  # noqa: E402
import kredi_hesaplama  # noqa: E402
import senaryo_sorusu  # noqa: E402
import turkiye_kurallari  # noqa: E402
import yapay_zeka  # noqa: E402
import eposta  # noqa: E402
import kullanici  # noqa: E402
import ozel_durumlar  # noqa: E402
import pusula  # noqa: E402
import rehber  # noqa: E402
import xai  # noqa: E402
from decision_support import (EGITIM_TEMERRUT_ORANI, MODEL_YOLU, OOF_YOLU, bddk_takip_tablosu,  # noqa: E402
                              hedef_orana_gore_esik, karar_ver, meta_yukle, taban_orani_duzelt)
from features import OZELLIK_SIRASI, kullanici_ozellikleri, oransal_ozellikler  # noqa: E402
from guven import guvenli_karar  # noqa: E402
from guven_arayuz import guven_karti, katman_yukle  # noqa: E402
from metin import aciklama_metni  # noqa: E402
from onay_plani import onay_plani  # noqa: E402
from oneri import hedef_bolge_esigi, onay_yollari  # noqa: E402
from rapor import pdf_raporu  # noqa: E402
from senaryo import gecikmesiz_aylar  # noqa: E402
from turkce import yuzde  # noqa: E402
from hizlandir import tek_is_parcacigi  # noqa: E402

ADLAR = {"limit_kullanim_orani": "Limit kullanımı", "odeme_orani": "Ödeme oranı",
         "gecikme_sayisi": "Gecikilen ay sayısı", "en_uzun_gecikme": "En uzun gecikme",
         "son_ay_gecikme": "Son ay gecikmesi", "AGE": "Yaş"}

st.set_page_config(page_title="Kredi Pusulası | Kredi Riski Tahmini", page_icon="🧭", layout="wide")

with open(os.path.join(KOK, "assets", "asistan.svg"), "rb") as _simge:
    ASISTAN_SIMGE = "data:image/svg+xml;base64," + base64.b64encode(_simge.read()).decode()
ASISTAN_RESMI = os.path.join(KOK, "assets", "asistan.png")
st.markdown("""
<style>
.st-key-asistan_kutu button p::before {content: ''; display: inline-block; width: 1.6rem; height: 1.6rem; margin-right: .4rem;
    vertical-align: middle; background: url(SIMGE_ADRESI) center / contain no-repeat;}
header[data-testid="stHeader"] {background: transparent; pointer-events: none;}
[data-testid="stToolbar"] > * {pointer-events: auto;}
[data-testid="stTabs"] {scroll-margin-top: 4.6rem;}
.block-container, [data-testid="stMainBlockContainer"] {max-width: 1180px; padding-top: 4.6rem; padding-bottom: 2rem;}
.ustbant {position: fixed; top: 0; left: 0; right: 0; height: 4rem; z-index: 998; display: flex; align-items: center; gap: .7rem;
          padding: 0 max(1.2rem, calc((100vw - 1180px) / 2 + 5rem)); background: #fff; border-bottom: 1px solid #DCE3EF;
          box-shadow: 0 2px 10px rgba(11,46,89,.08);}
.ustbant .logo {width: 2.4rem; height: 2.4rem; flex: none;}
.ustbant b {display: block; font-size: 1.2rem; color: #0B2E59; line-height: 1.15; white-space: nowrap;}
.ustbant small {display: block; font-size: .74rem; opacity: .65;}
.st-key-kahraman {padding: 2.2rem 16rem 1.8rem 2.2rem; border-radius: 18px; margin: .2rem 0 .4rem 0; color: #fff;
       background: url(PUSULA_ADRESI) right 2rem center / 12.5rem no-repeat,
                   linear-gradient(120deg, #0B2E59 0%, #0B4EA2 65%, #1673C9 100%);}
.st-key-kahraman h1 {margin: 0; font-size: 2.1rem; line-height: 1.2; color: #fff; max-width: 40rem; padding: 0;}
.st-key-kahraman p {color: #fff;}
.st-key-kahraman button {border-radius: 999px; background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.45);
       color: #fff; min-height: 2rem; padding: .25rem .9rem;}
.st-key-kahraman button p {font-size: .82rem;}
.st-key-kahraman button:hover, .st-key-kahraman button:focus:not(:active) {background: #fff; border-color: #fff;}
.st-key-kahraman button:hover p, .st-key-kahraman button:focus:not(:active) p {color: #0B2E59;}
.st-key-hizli button {min-height: 3.6rem; font-weight: 600; background: #fff; border: 1px solid #DCE3EF;
                      box-shadow: 0 2px 10px rgba(11,46,89,.07);}
.st-key-hizli button:hover {border-color: #0B4EA2; box-shadow: 0 4px 16px rgba(11,78,162,.18);}
[data-testid="stTabs"] [role="tablist"] {background: #fff; border: 1px solid #DCE3EF;
       border-radius: 14px; padding: .3rem; gap: .25rem; box-shadow: 0 2px 10px rgba(11,46,89,.06); overflow-x: auto;}
[data-testid="stTabs"] [data-testid="stTab"] {border-radius: 10px; padding: 0 1rem; height: 2.5rem; border: 0;}
[data-testid="stTabs"] [data-testid="stTab"]:hover {background: #EDF2FB;}
[data-testid="stTabs"] [data-testid="stTab"][aria-selected="true"] {background: #0B2E59;}
[data-testid="stTabs"] [data-testid="stTab"][aria-selected="true"] p {color: #fff;}
[data-testid="stTabs"] [data-testid="stTab"] p {font-size: 1rem; font-weight: 600;}
[data-testid="stTabs"] .react-aria-SelectionIndicator {display: none;}
.rota {list-style: none; display: flex; gap: .6rem; padding: 0; margin: .4rem 0 1rem 0;}
.rota li {flex: 1 1 0; position: relative; margin: 0; padding: .9rem .75rem .75rem .75rem; background: #fff;
          border: 1px solid #DCE3EF; border-top: 4px solid var(--c); border-radius: 12px;}
.rota li:not(:last-child)::after {content: '›'; position: absolute; right: -.55rem; top: 40%; color: #64748B;
          font-size: 1.3rem; line-height: 1; z-index: 1;}
.rota i {display: grid; place-items: center; width: 1.6rem; height: 1.6rem; border-radius: 50%; background: var(--c);
          color: #fff; font-style: normal; font-weight: 700; font-size: .8rem; margin-bottom: .4rem;}
.rota b {display: block; font-size: .86rem;}
.rota span {display: block; font-size: .78rem; opacity: .75; line-height: 1.35;}
.kadran {display: block; width: 100% !important; max-width: 17rem !important; height: auto !important; margin: 0 auto;}
.giris-baslik {text-align: center; margin-bottom: .6rem;}
.giris-baslik img {width: 3.4rem; height: 3.4rem;}
.giris-baslik b {display: block; font-size: 1.15rem; color: #0B2E59; margin-top: .4rem;}
.giris-baslik span {font-size: .82rem; opacity: .7;}
[data-testid="stExpander"] details {background: #fff;}
.altbilgi {margin-top: 2.5rem; padding: 1.4rem 1.6rem; border-radius: 16px; background: #0B2E59; color: #C9D6EA;
           font-size: .82rem; display: flex; flex-wrap: wrap; gap: 1.2rem 2.5rem;}
.altbilgi div {flex: 1 1 14rem;}
.altbilgi b {display: block; color: #fff; font-size: .95rem; margin-bottom: .3rem;}
.karar {padding: 1rem 1.3rem; border-radius: 12px; border-left: 8px solid var(--c); background: var(--bg);}
.karar .b {font-size: .85rem; opacity: .75; margin: 0;}
.karar .r {font-size: 2.3rem; font-weight: 700; margin: .1rem 0; line-height: 1.1;}
.karar .k {font-size: 1.15rem; font-weight: 600; margin: 0;}
.gauge-etiket {display: flex; flex-wrap: wrap; justify-content: space-between; gap: .2rem .8rem; font-size: .8rem; margin-top: .4rem;}
.st-key-ust_araclar {position: fixed; top: .75rem; right: max(3.8rem, calc((100vw - 1180px) / 2 + 5rem));
                     width: auto !important; z-index: 999;}
.st-key-ust_araclar button {border-radius: 999px; background: #fff; box-shadow: 0 3px 12px rgba(11,46,89,.18);}
.st-key-asistan_kutu button, .st-key-asistan_kutu button:hover, .st-key-asistan_kutu button:focus,
.st-key-asistan_kutu button:active, .st-key-asistan_kutu button[aria-expanded="true"] {
    background: #E8590C !important; color: #fff !important; border-color: #E8590C !important;}
@media (max-width: 640px) {
  .ustbant {padding: 0 .7rem; gap: .45rem;}
  [data-testid="stToolbar"] {display: none;}
  .ustbant .logo {width: 1.9rem; height: 1.9rem;}
  .ustbant b {font-size: .9rem;}
  .ustbant small {display: none;}
  .st-key-kahraman {padding: 1.3rem 1.1rem; background: linear-gradient(120deg, #0B2E59, #0B4EA2 65%, #1673C9);}
  .rota {flex-direction: column; gap: .45rem;}
  .rota li {display: flex; gap: .7rem; align-items: center; border-top-width: 1px; border-left: 4px solid var(--c);
            padding: .55rem .7rem;}
  .rota li::after {display: none;}
  .rota i {flex: none; margin: 0;}
  [data-testid="stTabs"] [role="tablist"] {flex-wrap: wrap; height: auto; overflow: visible;}
  [data-testid="stTabs"] [data-testid="stTab"] {padding: 0 .55rem; height: 2.2rem;}
  [data-testid="stTabs"] [data-testid="stTab"] p {font-size: .86rem;}
  .st-key-kahraman h1 {font-size: 1.4rem;}
  .st-key-ust_araclar {right: .6rem; top: .75rem; gap: .3rem !important;}
  .st-key-ust_araclar button {padding: .2rem .6rem;}
  .st-key-ust_araclar button p {font-size: .8rem;}
  .st-key-hizli [data-testid="stHorizontalBlock"] {flex-wrap: wrap; gap: .5rem;}
  .st-key-hizli [data-testid="stColumn"] {min-width: calc(50% - .25rem) !important; flex: 1 1 calc(50% - .25rem) !important;}
}
[data-testid="stPopoverBody"] {width: min(440px, 94vw); max-height: 78vh !important; overflow-y: auto !important;}
.yol {padding: .8rem 1rem; border-radius: 10px; border: 1px solid rgba(128,128,128,.35); margin-bottom: .6rem;}
.yol b {font-size: .95rem;}
.kutu {padding: 1rem 1.2rem; border-radius: 12px; border: 1px solid rgba(128,128,128,.35); margin: .6rem 0; height: 100%;}
.kutu p {margin: 0 0 .5rem 0;}
.kutu .buyuk {font-size: 2.6rem; font-weight: 700; line-height: 1;}
.kutu .not {font-size: .78rem; opacity: .65; margin: .4rem 0 0 0;}
.yuz {display: grid; grid-template-columns: repeat(20, 1fr); gap: 4px; max-width: 420px;}
.yuz i {aspect-ratio: 1; border-radius: 50%; display: block;}
.serit {height: 12px; border-radius: 8px; background: rgba(128,128,128,.28); overflow: hidden;}
.serit span {display: block; height: 100%; background: #2F6DB5;}
.etki {display: grid; grid-template-columns: minmax(7rem, 11rem) 1fr 3.2rem; gap: .6rem; align-items: center; margin: .35rem 0; font-size: .86rem;}
.etki b {text-align: right; font-variant-numeric: tabular-nums;}
.akis {display: flex; flex-wrap: wrap; gap: .5rem; margin: .4rem 0 1rem 0;}
.akis div {flex: 1 1 9rem; padding: .7rem .8rem; border-radius: 10px; border: 1px solid rgba(47,109,181,.4);
           background: rgba(47,109,181,.08); font-size: .82rem;}
.akis b {display: block; font-size: .92rem; margin-bottom: .2rem;}
.eksen {position: relative; height: 14px; background: rgba(128,128,128,.14); border-radius: 4px;}
.eksen:after {content: ""; position: absolute; left: 50%; top: -2px; bottom: -2px; width: 1px; background: rgba(128,128,128,.8);}
.eksen i {position: absolute; top: 0; bottom: 0; border-radius: 3px;}
</style>
<div class="ustbant">
  <img class="logo" alt="" src="LOGO_ADRESI">
  <div><b>Kredi Pusulası</b><small>Açıklanabilir yapay zekâ ile kredi riski tahmini</small></div>
</div>
""".replace("SIMGE_ADRESI", ASISTAN_SIMGE).replace("LOGO_ADRESI", pusula.veri_adresi(pusula.logo_svg()))
            .replace("PUSULA_ADRESI", pusula.veri_adresi(pusula.suslu_pusula_svg())), unsafe_allow_html=True)


@st.cache_resource
def yukle():
    return tek_is_parcacigi(joblib.load(MODEL_YOLU)), meta_yukle()


model, meta = yukle()
ESIK_ONAY = meta["esik_onay"]
ESIK_RED = meta["esik_red"]


@st.cache_data
def oof_yukle():
    d = np.load(OOF_YOLU)
    return d["y"], d["p"]


@st.cache_data
def esikleri_hesapla(hedef_oran: float | None):
    """Eşikler yalnızca eğitim verisinin out-of-fold olasılıklarıyla, hedef popülasyon oranına göre seçilir."""
    if hedef_oran is None:
        return ESIK_ONAY, ESIK_RED
    y, p = oof_yukle()
    return hedef_orana_gore_esik(y, p, hedef_oran), ESIK_RED


@st.cache_data
def test_hazirla():
    df = analiz.test_verisi()
    X = oransal_ozellikler(df)
    return df, X, model.predict_proba(X)[:, 1]


df_test, X_test, p_test = test_hazirla()


# "Unutulan küçük borç" kuralını göstermek için sentetik örnek
ORNEK_UNUTULAN = {"toplam_kart_limiti_tl": 50000, "kart_borcu_tl": 25000, "aylik_odenen_tl": 20000, "yas": 30,
                  "son_6_ay_gecikme_sayisi": 1, "en_uzun_gecikme_ay": 2, "son_ay_gecikme_ay": 2, "gecikmis_borc_tl": 150,
                  "aylik_gelir_tl": 40000, "findeks_notu": 0}


def _eposta_ayari():
    """(adres, şifre) tanımlıysa döndürür; yoksa None ve kayıt e-postasız çalışır."""
    def oku(ad):
        try:
            return st.secrets.get(ad) or os.environ.get(ad)
        except FileNotFoundError:  # secrets dosyası yok
            return os.environ.get(ad)
    adres, sifre = oku("EPOSTA_ADRES"), oku("EPOSTA_SIFRE")
    return (adres, sifre) if adres and sifre else None


def _gonderici(ayar, amac):
    return lambda alici, kod: eposta.kod_gonder(alici, kod, amac, *ayar)


def kayit_dogrulamali(ayar):
    """İki adım: bilgileri al ve kod yolla, sonra kodu doğrulayıp hesabı aç."""
    bekleyen = st.session_state.get("kayit_eposta")
    if not bekleyen:
        with st.form("kayit_formu", border=False):
            ad = st.text_input("Kullanıcı adı", help="3-32 karakter: harf (Türkçe karakter olmadan), rakam, _ . -")
            adres = st.text_input("E-posta", placeholder="ornek@mail.com")
            parola = st.text_input("Parola", type="password", help="En az 8 karakter; harf ve rakam içermeli.")
            tekrar = st.text_input("Parola (tekrar)", type="password")
            if st.form_submit_button("Doğrulama kodu gönder", type="primary", width="stretch"):
                if parola != tekrar:
                    st.error("Parolalar aynı değil.")
                else:
                    try:
                        st.session_state["kayit_eposta"] = kullanici.kayit_kodu_iste(
                            ad, parola, adres, _gonderici(ayar, "Hesap açma"))
                        st.rerun()
                    except (kullanici.KullaniciHatasi, eposta.EpostaHatasi) as hata:
                        st.error(str(hata))
        return
    st.info(f"**{bekleyen}** adresine 6 haneli kod gönderdik. Gelmediyse spam klasörüne bakın.")
    with st.form("kod_formu", border=False):
        kod = st.text_input("Doğrulama kodu", max_chars=6)
        if st.form_submit_button("Doğrula ve hesabı aç", type="primary", width="stretch"):
            try:
                st.session_state["kullanici"] = kullanici.kaydi_dogrula(bekleyen, kod)
                del st.session_state["kayit_eposta"]
                st.rerun()
            except kullanici.KullaniciHatasi as hata:
                st.error(str(hata))
    st.button("↩️ Geri dön / yeniden kod iste", on_click=st.session_state.pop, args=("kayit_eposta", None))


def parola_unuttum(ayar):
    with st.expander("🔑 Parolamı unuttum"):
        bekleyen = st.session_state.get("sifirlama_eposta")
        if not bekleyen:
            with st.form("unuttum_formu", border=False):
                adres = st.text_input("Kayıtlı e-posta adresiniz")
                if st.form_submit_button("Kod gönder", width="stretch"):
                    try:
                        st.session_state["sifirlama_eposta"] = kullanici.sifirlama_kodu_iste(
                            adres, _gonderici(ayar, "Parola sıfırlama"))
                        st.rerun()
                    except (kullanici.KullaniciHatasi, eposta.EpostaHatasi) as hata:
                        st.error(str(hata))
            return
        st.info(f"**{bekleyen}** kayıtlıysa 6 haneli kod gönderildi.")
        with st.form("sifirlama_formu", border=False):
            kod = st.text_input("Sıfırlama kodu", max_chars=6)
            yeni = st.text_input("Belirlemek istediğiniz parola", type="password",
                                 help="En az 8 karakter; harf ve rakam içermeli.")
            if st.form_submit_button("Parolayı yenile", width="stretch"):
                try:
                    st.session_state["kullanici"] = kullanici.parola_sifirla(bekleyen, kod, yeni)
                    del st.session_state["sifirlama_eposta"]
                    st.rerun()
                except kullanici.KullaniciHatasi as hata:
                    st.error(str(hata))
        st.button("↩️ Geri dön", on_click=st.session_state.pop, args=("sifirlama_eposta", None))


def giris_paneli():
    """Sağ üstteki pencerede isteğe bağlı kullanıcı girişi ve başvuru geçmişi."""
    ad = st.session_state.get("kullanici")

    def oturum_ac(yeni_ad, parola):
        try:
            dogru = kullanici.giris_yap(yeni_ad, parola)
        except kullanici.KullaniciHatasi as hata:
            st.error(str(hata))
            return
        if dogru:
            st.session_state["kullanici"] = yeni_ad.strip().lower()
            st.rerun()
        st.error("Kullanıcı adı veya parola hatalı.")

    if not ad:
        st.markdown(
            f'<div class="giris-baslik"><img alt="" src="{pusula.veri_adresi(pusula.logo_svg())}">'
            '<b>Rotanızı kaydedin</b><span>Giriş isteğe bağlıdır. Giriş yaparsanız riskinizin '
            'zaman içinde nasıl değiştiğini görürsünüz.</span></div>', unsafe_allow_html=True)
        s_giris, s_kayit = st.tabs(["Giriş yap", "Kayıt ol"])
        with s_giris, st.form("giris_formu", border=False):
            yeni_ad = st.text_input("Kullanıcı adı", placeholder="örn. meryem")
            parola = st.text_input("Parola", type="password")
            if st.form_submit_button("Giriş yap", type="primary", width="stretch"):
                oturum_ac(yeni_ad, parola)
        ayar = _eposta_ayari()
        with s_giris:
            if ayar:
                parola_unuttum(ayar)
        with s_kayit:
            if ayar:
                kayit_dogrulamali(ayar)
            else:
                with st.form("kayit_formu", border=False):
                    yeni_ad = st.text_input("Kullanıcı adı", help="3-32 karakter: harf (Türkçe karakter olmadan), rakam, _ . -")
                    parola = st.text_input("Parola", type="password", help="En az 8 karakter; harf ve rakam içermeli.")
                    tekrar = st.text_input("Parola (tekrar)", type="password")
                    if st.form_submit_button("Hesap oluştur", type="primary", width="stretch"):
                        if parola != tekrar:
                            st.error("Parolalar aynı değil.")
                        else:
                            try:
                                kullanici.kayit_ol(yeni_ad, parola)
                                oturum_ac(yeni_ad, parola)
                            except kullanici.KullaniciHatasi as hata:
                                st.error(str(hata))
                st.caption("E-posta doğrulama bu kurulumda henüz ayarlanmamış.")
        st.caption("🔒 Parola şifrelenmiş özet olarak saklanır. Bu bir akademik prototiptir: gerçek parolanızı kullanmayın; "
                   "kayıtlar sunucu yeniden başlarsa silinebilir. E-postanız yalnızca doğrulama ve parola yenileme için "
                   "saklanır, hesabınızı silince o da silinir.")
        return
    st.write(f"Giriş yapan: **{ad}**")
    kayitlar = kullanici.gecmis(ad)
    if kayitlar:
        st.dataframe(pd.DataFrame([{"Zaman (UTC)": k["zaman"][:16].replace("T", " "), "Risk (%)": round(k["risk"] * 100, 1),
                                    "Karar": k["nihai_karar"]} for k in kayitlar]), hide_index=True)
        if len(kayitlar) > 1:
            st.caption("Risk geçmişiniz (eskiden yeniye)")
            st.line_chart(pd.DataFrame({"Başvuru": range(1, len(kayitlar) + 1),
                                        "Risk (%)": [round(k["risk"] * 100, 1) for k in reversed(kayitlar)]}),
                          x="Başvuru", y="Risk (%)")
        if st.button("Geçmişimi sil"):
            kullanici.gecmisi_sil(ad)
            st.rerun()
    else:
        st.caption("Henüz kayıtlı başvuru yok.")
    with st.expander("⚙️ Hesap ayarları"):
        with st.form("parola_formu", border=False, clear_on_submit=True):
            eski = st.text_input("Mevcut parola", type="password")
            yeni = st.text_input("Yeni parola", type="password", help="En az 8 karakter; harf ve rakam içermeli.")
            yeni2 = st.text_input("Yeni parola (tekrar)", type="password")
            if st.form_submit_button("Parolayı değiştir", width="stretch"):
                if yeni != yeni2:
                    st.error("Yeni parolalar aynı değil.")
                else:
                    try:
                        kullanici.parola_degistir(ad, eski, yeni)
                        st.success("Parolanız değiştirildi.")
                    except kullanici.KullaniciHatasi as hata:
                        st.error(str(hata))
        with st.form("silme_formu", border=False, clear_on_submit=True):
            parola = st.text_input("Hesabı silmek için parolanız", type="password")
            onay = st.checkbox("Hesabım ve geçmişim kalıcı olarak silinsin")
            if st.form_submit_button("Hesabımı sil", width="stretch"):
                if not onay:
                    st.error("Silmek için onay kutusunu işaretleyin.")
                else:
                    try:
                        kullanici.hesabi_sil(ad, parola)
                        del st.session_state["kullanici"]
                        st.rerun()
                    except kullanici.KullaniciHatasi as hata:
                        st.error(str(hata))
    if st.button("Çıkış yap"):
        del st.session_state["kullanici"]
        st.rerun()


def _girdi_yap(degerler) -> pd.DataFrame:
    return pd.DataFrame([list(degerler)], columns=OZELLIK_SIRASI)


@st.cache_data(show_spinner="Açıklama hesaplanıyor...")
def shap_hesapla(degerler: tuple, hedef_oran: float | None = None):
    donustur = None
    if hedef_oran is not None:
        def donustur(p):
            return taban_orani_duzelt(p, EGITIM_TEMERRUT_ORANI, hedef_oran / 100)
    return xai.shap_etkileri(model, _girdi_yap(degerler), X_test, donustur)


@st.cache_data(show_spinner="LIME açıklaması hesaplanıyor...")
def lime_hesapla(degerler: tuple):
    return xai.lime_etkileri(model, _girdi_yap(degerler), X_test)


# Aynı girdi için pahalı hesaplar her tıklamada yinelenmesin
@st.cache_data(max_entries=50, show_spinner=False)
def gorevleri_hesapla(degerler: tuple, kart_limiti: float, hedef_oran: float | None):
    return koc.gorevler(model, _girdi_yap(degerler), kart_limiti,
                        risk_duzeltici({"uyarlandi": hedef_oran is not None, "hedef_oran": hedef_oran}))


@st.cache_data(max_entries=50, show_spinner=False)
def senaryolari_hesapla(degerler: tuple, e_onay: float, e_red: float, hedef_oran: float | None):
    return analiz.senaryolar(model, _girdi_yap(degerler), e_onay, e_red,
                             risk_duzeltici({"uyarlandi": hedef_oran is not None, "hedef_oran": hedef_oran}))


@st.cache_data(max_entries=50, show_spinner=False)
def medyan_etki_hesapla(degerler: tuple):
    return analiz.aciklama(model, _girdi_yap(degerler), X_test)


RENK = {"Onayla": ("#2E9E5B", "rgba(46,158,91,.14)"),
        "Manuel İnceleme": ("#E0A100", "rgba(224,161,0,.16)"),
        "Reddet": ("#D64545", "rgba(214,69,69,.14)")}
KARAR_ACIKLAMA = {"Onayla": "Risk düşük; otomatik onay bölgesinde.",
                  "Manuel İnceleme": "Risk orta düzeyde; bir uzman değerlendirmeli.",
                  "Reddet": "Risk yüksek; reddedilme bölgesinde."}


def risk_karti(risk: float, karar: str, esik_onay: float, esik_red: float, ozel_kural: bool = False):
    renk, zemin = RENK[karar]
    anlatim = ("Özel durum kuralıyla değişti; aşağıdaki açıklamaya bakın." if ozel_kural else KARAR_ACIKLAMA[karar])
    kadran, kart = st.columns([1, 1.7], vertical_alignment="center")
    kadran.markdown(f'<img class="kadran" alt="Risk pusulası: %{risk * 100:.1f}, {karar}" '
                    f'src="{pusula.veri_adresi(pusula.kadran_svg(risk, karar, esik_onay, esik_red))}">',
                    unsafe_allow_html=True)
    onay, red = esik_onay * 100, esik_red * 100
    kart.markdown(
        f'<div class="karar" style="--c:{renk};--bg:{zemin}">'
        f'<p class="b">Temerrüt risk olasılığı</p><p class="r">%{risk * 100:.1f}</p>'
        f'<p class="k">Karar önerisi: {karar}</p>'
        f'<p class="b">{anlatim}</p></div>'
        f'<div class="gauge-etiket"><span>🟢 Onayla: %{onay:.0f} altı</span>'
        f'<span>🟡 İnceleme: %{onay:.0f}-%{red:.0f}</span>'
        f'<span>🔴 Reddet: %{red:.0f} ve üstü</span></div>', unsafe_allow_html=True)


SEKMELER = ["📝 Başvuru", "🏛️ Bankalar", "🔍 Model", "⚙️ Diğer", "📖 Rehber"]


BANKA_HESAP, BANKA_UYGUN = "🧮 Kredi hesapla", "✅ Bana uygun mu?"


DIGER_SEKMELER = ["📂 Toplu tahmin", "💰 Maliyet", "⚖️ Adalet", "🇹🇷 Türkiye"]


def sekmeye_git(sekme, kredi_turu=None, banka_sekmesi=BANKA_HESAP, diger_sekmesi=None):
    st.session_state["sekme"] = sekme
    st.session_state["banka_sekme"] = banka_sekmesi
    if diger_sekmesi:
        st.session_state["diger_sekme"] = diger_sekmesi
    st.session_state["kaydir"] = st.session_state["kaydir_sayaci"] = st.session_state.get("kaydir_sayaci", 0) + 1
    if kredi_turu:
        st.session_state["kredi_turu"] = kredi_turu


with st.container(key="kahraman"):
    st.markdown("# Kredide yönünüzü bilin")
    st.markdown("Başvurmadan önce riskinizi görün: nedenini öğrenin, onaya giden rotanızı çizin.")
    with st.container(horizontal=True):
        st.button("🔎 Nedenleri nasıl açıklanıyor?", on_click=sekmeye_git, args=(SEKMELER[2],), key="rozet_neden")
        st.button("🏛️ 13 banka karşılaştırması", on_click=sekmeye_git, args=(SEKMELER[1], "İhtiyaç"), key="rozet_banka")
        st.button("🇹🇷 BDDK kuralları", on_click=sekmeye_git, args=(SEKMELER[3], None, BANKA_HESAP, DIGER_SEKMELER[3]),
                  key="rozet_kural")
        st.button("🎓 Akademik prototip", on_click=sekmeye_git, args=(SEKMELER[2],), key="rozet_akademik")

with st.container(key="hizli"):
    for sutun, (etiket, sekme, kredi_turu) in zip(st.columns(4), [
            ("📝 Risk sorgula", SEKMELER[0], None), ("🛋️ İhtiyaç kredisi", SEKMELER[1], "İhtiyaç"),
            ("🏠 Konut kredisi", SEKMELER[1], "Konut"), ("🚗 Taşıt kredisi", SEKMELER[1], "Taşıt")]):
        sutun.button(etiket, on_click=sekmeye_git, args=(sekme, kredi_turu), width="stretch", key=f"hizli_{etiket}")

t1, t2, t4, t_diger, t_rehber = st.tabs(SEKMELER, key="sekme", on_change="rerun")
with t_diger:
    t3, t5, t6, t7 = st.tabs(DIGER_SEKMELER, key="diger_sekme", on_change="rerun")

kaydir = st.session_state.pop("kaydir", None)
if kaydir:  # düğmeyle gidilen bölüm ekranda görünsün
    st.html(f"<script>/* {kaydir} */ document.querySelector('.st-key-asistan_kutu button[aria-expanded=true]')?.click();"
            " setTimeout(() => document.querySelector('[data-testid=\"stTabs\"]')"
            ".scrollIntoView({behavior: 'smooth'}), 150);</script>", unsafe_allow_javascript=True)

with t_diger:
    qr_yolu = os.path.join(KOK, "reports", "poster", "qr_demo.png")
    if os.path.exists(qr_yolu):
        with st.expander("📱 Telefonunda dene"):
            st.image(qr_yolu, caption="Kamerayla okutun: canlı demo", width=220)


def gemini_anahtari():
    try:
        return st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
    except FileNotFoundError:  # secrets dosyası yok
        return os.environ.get("GEMINI_API_KEY")


def risk_duzeltici(s):
    return (lambda p: taban_orani_duzelt(p, EGITIM_TEMERRUT_ORANI, s["hedef_oran"] / 100)) if s["uyarlandi"] else None


def sesli_soru_gonder():
    st.session_state["gonderilecek"] = st.session_state.get("ses_metni", "").strip()
    st.session_state["ses_bekliyor"] = False


def sesli_soru_sil():
    st.session_state["ses_bekliyor"] = False


# asistanın "beni oraya götür" hedefleri -> sekmeye_git argümanları
YONLER = {"rehber": (SEKMELER[4],), "konut": (SEKMELER[1], "Konut"), "tasit": (SEKMELER[1], "Taşıt"),
          "bankalar": (SEKMELER[1],), "model": (SEKMELER[2],)}


def baglam_olustur(s, basit=False):
    """Yapay zekâya verilen sonuç özeti (ad ve parola içermez)."""
    girdi = s["girdi"]
    secenekler = bank_matching.kredi_secenekleri(
        risk_olasiligi=s["risk"], karar=s["ozel"].nihai_karar, yas=int(s["yas"]),
        aylik_gelir=float(s["aylik_gelir"]), mevcut_aylik_borc_odemesi=float(s["mevcut_borc"]),
        gelir_belgesi_var=s["gelir_belgesi"], findeks_notu=int(s["findeks"]) if s["findeks"] > 0 else None)
    return {"risk": round(s["risk"] * 100, 1), "karar": s["ozel"].nihai_karar, "basit_anlat": basit,
            "girdiler": {k: round(float(v), 2) for k, v in girdi.iloc[0].items()},
            "kredi_secenekleri": secenekler.to_dict("records"),
            "nedenler": aciklama_metni(shap_hesapla(tuple(float(x) for x in girdi.iloc[0]),
                                                    s["hedef_oran"] if s["uyarlandi"] else None), girdi),
            "ozel_durumlar": [f"{d.ad}: {d.aciklama}" for d in s["ozel"].durumlar],
            "turkiye_kurallari": turkiye_kurallari.ozet(float(s["kart_limiti"]), float(s["ort_borc"])),
            "gorevler": [g.baslik for g in gorevleri_hesapla(tuple(float(x) for x in girdi.iloc[0]), s["kart_limiti"],
                                                            s["hedef_oran"] if s["uyarlandi"] else None)]}


# ------------------------------------------------------------------ Başvuru
with t1:
    profiller = pd.read_csv(os.path.join(KOK, "data", "external", "ornek_profiller.csv"))
    st.button("📖 Bu uygulama nasıl kullanılır?", on_click=sekmeye_git, args=(SEKMELER[4],), key="rehbere_git")

    def sifirla():
        tur = st.session_state.get("tur", 0) + 1
        ad = st.session_state.get("kullanici")
        hak = st.session_state.get("yz_sayisi", 0)
        st.session_state.clear()
        st.session_state["tur"] = tur
        st.session_state["yz_sayisi"] = hak
        if ad:
            st.session_state["kullanici"] = ad

    def unutulan_ornegi_yukle():
        sifirla()
        st.session_state["ornek"] = True
        st.session_state["otomatik"] = True

    def senaryo_yukle(profil, tutar=None):
        """Hazır örneği doldurur ve hemen değerlendirir (demo için)."""
        sifirla()
        st.session_state[f"profil{st.session_state['tur']}"] = profil
        if tutar:
            st.session_state["demo_tutar"] = tutar
        st.session_state["otomatik"] = True

    def okunani_forma_aktar():
        degerler = st.session_state["ekstre"]
        sifirla()
        st.session_state["okunan"] = degerler

    with st.expander("📸 Ekstre fotoğrafından otomatik doldur (yapay zekâ)", expanded=bool(st.session_state.get("ekstre"))):
        anahtar = gemini_anahtari()
        st.caption("Görsel Google Gemini'ye gönderilir. Gerçek ekstre yerine örnek görseli kullanın; gerçek ekstre "
                   "yükleyecekseniz ad ve kart numarasını kapatın.")
        with open(os.path.join(KOK, "assets", "ornek_ekstre.png"), "rb") as dosya:
            st.download_button("⬇️ Sentetik örnek ekstre", dosya.read(), "ornek_ekstre.png", "image/png")
        yuklenen = st.file_uploader("Ekstre görseli (PNG ya da JPG, en fazla 5 MB)", type=["png", "jpg", "jpeg"], max_upload_size=5)
        if not anahtar:
            st.info("Görsel okuma için Gemini anahtarı gerekir; bilgileri aşağıya elle de girebilirsiniz.")
        if st.button("🔍 Ekstreyi oku", disabled=not (anahtar and yuklenen and st.session_state.get("yz_sayisi", 0) < 15)):
            if yuklenen.size > 5 * 1024 * 1024:
                st.error("Dosya 5 MB'tan büyük.")
            else:
                with st.spinner("Ekstre okunuyor..."):
                    degerler, hata = yapay_zeka.ekstre_oku(yuklenen.getvalue(), yuklenen.type, anahtar)
                st.session_state["yz_sayisi"] = st.session_state.get("yz_sayisi", 0) + 1
                st.session_state["ekstre"] = degerler
                if hata:
                    st.error(f"Okunamadı: {hata}")
        if st.session_state.get("ekstre"):
            adlar = {"toplam_kart_limiti_tl": "Kart limiti", "kart_borcu_tl": "Dönem borcu", "aylik_odenen_tl": "Ödenen tutar"}
            for sutun, (alan, deger) in zip(st.columns(3), st.session_state["ekstre"].items()):
                sutun.metric(adlar[alan], f"{deger:,} TL".replace(",", "."))
            st.button("✅ Doğru, forma aktar", on_click=okunani_forma_aktar, type="primary")

    with st.container(border=True):
        st.markdown("**🎬 Tek tıkla dene** · örnek kişi doldurulur ve sonuç hemen hesaplanır")
        with st.container(horizontal=True, key="senaryolar"):
            st.button("✅ Düzenli ödeyen", on_click=senaryo_yukle, args=("Guvenli profil",), key="senaryo_guvenli")
            st.button("⚠️ Sürekli geciken", on_click=senaryo_yukle, args=("Riskli profil",), key="senaryo_riskli")
            st.button("🧾 Küçük borcunu unutan", on_click=unutulan_ornegi_yukle, key="ornek_unutulan")
            st.button("💸 Geliri yetmeyen", on_click=senaryo_yukle, args=("Yeni mezun", 500_000), key="senaryo_gelir")

    tur = st.session_state.get("tur", 0)
    secim = st.selectbox("Örnek profil (sentetik)", ["Kendim gireceğim", *profiller["profil"]], key=f"profil{tur}")
    if secim != "Kendim gireceğim":
        o = profiller[profiller["profil"] == secim].iloc[0]
    else:
        o = ORNEK_UNUTULAN if st.session_state.get("ornek") else st.session_state.get("okunan")

    def v(sutun, varsayilan):
        return varsayilan if o is None else int(o.get(sutun, varsayilan))

    if st.session_state.get("okunan"):
        st.success("Ekstreden okunan tutarlar forma aktarıldı. Tek ekstre 6 aylık ortalamayı göstermez; kontrol edip düzeltin.")
    with st.container(border=True):
        st.subheader("1 · Kartınız ve ödemeleriniz")
        sol, sag = st.columns(2)
        with sol:
            kart_limiti = st.number_input("Toplam kart limiti (TL)", min_value=1000, value=v("toplam_kart_limiti_tl", 50000), step=1000, key=f"kl{secim}{tur}")
            ort_borc = st.number_input("Son 6 ayda ortalama aylık ekstre borcu (TL)", min_value=0, value=v("kart_borcu_tl", 15000), step=500, key=f"ob{secim}{tur}")
            ort_odeme = st.number_input("Son 6 ayda ortalama aylık ödediğiniz tutar (TL)", min_value=0, value=v("aylik_odenen_tl", 5000), step=500, key=f"oo{secim}{tur}")
            yas = st.number_input("Yaş", min_value=18, max_value=79, value=v("yas", 30), key=f"y{secim}{tur}")
        with sag:
            gecikme_sayisi = st.slider("Son 6 ayda kaç ay ödeme gecikti?", 0, 6, v("son_6_ay_gecikme_sayisi", 0), key=f"gs{secim}{tur}")
            en_uzun = st.slider("En uzun gecikme (ay)", 0, 8, v("en_uzun_gecikme_ay", 0), key=f"eu{secim}{tur}")
            son_ay = st.slider("Son ayda gecikme (ay, 0 = gecikme yok)", 0, 8, v("son_ay_gecikme_ay", 0), key=f"sa{secim}{tur}")
            gecikmis_borc = st.number_input("Gecikmiş (ödenmemiş) borç tutarı (TL)", min_value=0, value=v("gecikmis_borc_tl", 0), step=50, key=f"gc{secim}{tur}",
                                            help="Model bu tutarı görmez; yalnızca 'unutulan küçük borç' özel durum kuralında kullanılır.")

    with st.container(border=True):
        st.subheader("2 · Kredi talebiniz")
        k1, k2 = st.columns(2)
        with k1:
            aylik_gelir = st.number_input("Aylık net gelir (TL)", min_value=0, value=v("aylik_gelir_tl", 40000), step=1000, key=f"ag{secim}{tur}")
            istenen_tutar = st.number_input("İstediğiniz kredi tutarı (TL)", min_value=1000, value=st.session_state.get("demo_tutar", 50000), step=1000, key=f"it{tur}")
            vade = st.slider("İstediğiniz vade (ay)", 3, 36, 24, key=f"vd{tur}")
        with k2:
            mevcut_borc = st.number_input("Mevcut aylık kredi/kart taksit ödemeleriniz (TL)", min_value=0, value=0, step=500, key=f"mb{tur}")
            gelir_belgesi = st.checkbox("Gelirimi belgeleyebilirim (bordro, vergi levhası, emekli belgesi vb.)", value=True, key=f"gb{tur}")
            findeks = st.number_input("Findeks kredi notunuz (bilmiyorsanız 0)", min_value=0, max_value=1900, value=v("findeks_notu", 0), step=10, key=f"fi{secim}{tur}")

    en_uzun = max(en_uzun, son_ay)
    if gecikme_sayisi == 0 and en_uzun > 0:
        st.warning("Gecikme ay sayısı 0 iken en uzun gecikme 0'dan büyük olamaz; gecikme ay sayısı 1 kabul edildi.")
        gecikme_sayisi = 1
    if gecikme_sayisi > 0 and en_uzun == 0:
        st.warning("Gecikme yaşanan ay varsa en uzun gecikme en az 1 aydır; 1 ay kabul edildi.")
        en_uzun = 1
    if gecikme_sayisi == 6 and son_ay == 0:
        st.warning("Son 6 ayın 6'sında gecikme varsa son ayda da gecikme vardır; son ay gecikmesi 1 ay kabul edildi.")
        son_ay = 1
        en_uzun = max(en_uzun, son_ay)

    if yas < 21:
        st.warning("Eğitim verisinde 21 yaş altı yok; bu yaş için tahmin güvenilir değildir.")

    with st.expander("⚙️ Hesaplama ayarı: hedef popülasyon (varsayılan: Türkiye)"):
        bddk = bddk_takip_tablosu().set_index("urun")["takip_orani_yuzde"]
        kart_tr, ihtiyac_tr = float(bddk["kredi_karti"]), float(bddk["ihtiyac_kredisi"])
        tayvan = round(EGITIM_TEMERRUT_ORANI * 100, 1)
        secenekler = {
            f"🇹🇷 Türkiye, kredi kartı (BDDK takip oranı %{kart_tr:.2f})": kart_tr,
            f"🇹🇷 Türkiye, ihtiyaç kredisi (BDDK takip oranı %{ihtiyac_tr:.2f})": ihtiyac_tr,
            f"Tayvan eğitim verisi (%{tayvan}, uyarlama yok)": tayvan,
            "Özel oran": None,
        }
        hedef_secim = st.selectbox("Risk hangi popülasyonun temerrüt oranına göre hesaplansın?", list(secenekler), key=f"hedef{tur}")
        hedef_oran = secenekler[hedef_secim]
        if hedef_oran is None:
            hedef_oran = st.number_input("Hedef popülasyon temerrüt oranı (%)", min_value=1.0, max_value=60.0, value=8.0, step=0.5)
        st.caption(
            "Model, davranışları (gecikme, limit kullanımı, ödeme oranı) Tayvan verisinden öğrenmiştir ve olasılıkları o verinin "
            f"%{tayvan} temerrüt oranına göre kalibredir. Türkiye seçeneğinde olasılık, güncel BDDK takip oranına göre sabit bir "
            "kaydırmayla uyarlanır ve **karar eşikleri de bu orana göre yeniden hesaplanır**. Özellik-temerrüt ilişkisinin "
            "Türkiye'de de aynı olduğu varsayılır; takip oranı ile modelin 'bir sonraki ay temerrüt' tanımı birebir aynı değildir."
        )

    basildi = st.button("⚖️ Karar Ver", type="primary", width="stretch", key="karar_ver")
    if st.session_state.pop("otomatik", False) or basildi:
        girdi = kullanici_ozellikleri(kart_limiti, ort_borc, ort_odeme, gecikme_sayisi, en_uzun, son_ay, yas)
        ham_risk = float(model.predict_proba(girdi)[0, 1])
        uyarlandi = abs(hedef_oran - round(EGITIM_TEMERRUT_ORANI * 100, 1)) > 1e-9  # ekrandaki varsayılan değer değiştiyse
        risk = taban_orani_duzelt(ham_risk, EGITIM_TEMERRUT_ORANI, hedef_oran / 100) if uyarlandi else ham_risk
        esik_onay, esik_red = esikleri_hesapla(hedef_oran / 100 if uyarlandi else None)
        st.toast("Sonuç hazır, aşağı kaydırın.", icon="👇")
        st.session_state["s"] = dict(
            girdi=girdi, risk=risk, ham_risk=ham_risk, uyarlandi=uyarlandi, hedef_oran=hedef_oran, esik_onay=esik_onay, esik_red=esik_red,
            kart_limiti=kart_limiti,
            ort_borc=ort_borc, ort_odeme=ort_odeme, yas=yas, aylik_gelir=aylik_gelir, istenen_tutar=istenen_tutar, vade=vade,
            mevcut_borc=mevcut_borc, gelir_belgesi=gelir_belgesi, findeks=findeks)
        ozel = ozel_durumlar.durumlari_bul(
            karar=karar_ver(risk, esik_onay, esik_red), gecikme_sayisi=gecikme_sayisi, en_uzun_gecikme=en_uzun,
            odeme_orani=float(girdi["odeme_orani"].iloc[0]), limit_kullanim_orani=float(girdi["limit_kullanim_orani"].iloc[0]),
            kart_limiti=kart_limiti, gecikmis_borc_tl=gecikmis_borc,
            mevcut_aylik_taksit_tl=mevcut_borc, aylik_gelir_tl=aylik_gelir,
            istenen_taksit_tl=bank_matching.tahmini_taksit(istenen_tutar, vade))
        st.session_state["s"]["ozel"] = ozel
        if st.session_state.get("kullanici"):
            kullanici.gecmise_ekle(st.session_state["kullanici"], risk, ozel.model_karari, ozel.nihai_karar,
                                   {"istenen_tutar": istenen_tutar, "vade": vade})

    st.button("↺ Formu sıfırla", on_click=sifirla)

    s = st.session_state.get("s")
    if s:
        girdi, risk = s["girdi"], s["risk"]
        e_onay, e_red = s["esik_onay"], s["esik_red"]
        ozel = s["ozel"]
        karar = ozel.nihai_karar
        duzelt = ((lambda p: taban_orani_duzelt(p, EGITIM_TEMERRUT_ORANI, s["hedef_oran"] / 100))
                  if s["uyarlandi"] else None)
        degerler = tuple(float(x) for x in girdi.iloc[0])

        st.divider()
        st.header("Sonuç")
        if s["uyarlandi"]:
            st.info(f"Olasılık, hedef popülasyon temerrüt oranı %{s['hedef_oran']:.2f} varsayımıyla uyarlandı; "
                    f"karar eşikleri bu orana göre hesaplandı (Onayla < %{e_onay * 100:.0f}, Reddet ≥ %{e_red * 100:.0f}).")
        risk_karti(risk, karar, e_onay, e_red, ozel.degisti)
        st.subheader("🗺️ Karar Rotası")
        st.caption("Sonucunuz bu duraklardan geçerek oluştu.")
        rota_yeri = st.empty()
        g1, g2 = st.columns([1.3, 1])
        g1.markdown(gorsel.yuz_kisi_html(risk, RENK[karar][0]), unsafe_allow_html=True)
        g2.markdown(gorsel.siralama_html(gorsel.daha_riskli_orani(s["ham_risk"], p_test)), unsafe_allow_html=True)

        if ozel.durumlar:
            st.subheader("Özel durumlar")
            if ozel.degisti:
                st.info(f"Model önerisi **{ozel.model_karari}** idi; özel durum kuralı sonrası öneri **{karar}** oldu.")
            for d in ozel.durumlar:
                st.markdown(f"**{d.ad}:** {d.aciklama}")
            if any(d.kod == "unutulan_kucuk_borc" for d in ozel.durumlar):
                kapali = float(model.predict_proba(ozel_durumlar.borc_kapaninca_girdi(girdi))[0, 1])
                kapali = duzelt(kapali) if duzelt else kapali
                st.markdown(f"Gecikme hiç olmamış sayılsaydı model riski yaklaşık **%{kapali * 100:.1f}** olurdu.")

        guven = guven_karti(girdi, s["ham_risk"], s["hedef_oran"] / 100 if s["uyarlandi"] else None)
        rota_yeri.markdown(pusula.rota_html(pusula.rota_adimlari(
            risk, ozel.model_karari, karar, [d.ad for d in ozel.durumlar], guven.guven_seviyesi)), unsafe_allow_html=True)
        _, guven_notu = guvenli_karar(karar, guven.guven_seviyesi)
        if guven_notu:
            st.warning("⚠️ " + guven_notu)

        try:
            etki = shap_hesapla(degerler, s["hedef_oran"] if s["uyarlandi"] else None)
            kaynak = "SHAP"
        except ImportError:
            etki = medyan_etki_hesapla(degerler)
            kaynak = "medyan referanslı etki"
        nedenler = aciklama_metni(etki, girdi, ilk=1)
        st.button("🏛️ Bu sonuca göre bankaları gör", on_click=sekmeye_git, args=(SEKMELER[1], None, BANKA_UYGUN),
                  key="bankalara_git", width="stretch")
        s_neden, s_yap, s_karne, s_kart, s_dene, s_detay = st.tabs(
            ["🔎 Neden?", "🧭 Ne yapmalıyım?", "📋 Karne", "🇹🇷 Kart kuralları", "🎚️ Dene", "🔬 Detay"])
        with s_karne:
            st.caption("Sonucunuzun tek sayfalık özeti: güçlü yanlar, dikkat edilecekler ve ilk adımlar.")
            kimlik = (degerler, round(risk, 6), karar)
            if st.button("✨ Karnemi hazırla"):
                anahtar = gemini_anahtari() if st.session_state.get("yz_sayisi", 0) < 15 else None
                with st.spinner("Karne hazırlanıyor..."):
                    metin, yz, hata = yapay_zeka.karne(baglam_olustur(s), anahtar)
                st.session_state["yz_sayisi"] = st.session_state.get("yz_sayisi", 0) + int(yz)
                st.session_state["karne"] = (kimlik, metin, hata)
            if st.session_state.get("karne", (None,))[0] == kimlik:
                _, metin, hata = st.session_state["karne"]
                with st.container(border=True):
                    st.markdown(metin)
                if hata:
                    st.caption(f"Yapay zekâya ulaşılamadı ({hata}); hazır karne gösteriliyor.")
                st.download_button("💾 Karneyi indir", metin, "kredi_karnesi.txt")
        with s_neden:
            st.subheader("Başlıca nedenler")
            st.markdown(nedenler)
            st.markdown(gorsel.etki_html(etki, ADLAR), unsafe_allow_html=True)
            st.caption("Puanlar yukarıdaki riskle aynı ölçektedir ve tipik bir müşteriye göre hesaplanır.")
            with st.expander("💡 SHAP ve LIME nedir, ne işe yarar?"):
                st.markdown("SHAP, modelin verdiği risk puanının **neden** öyle çıktığını gösterir: her bilginin (gecikme, limit "
                            "kullanımı, ödeme oranı, yaş) riski tipik bir müşteriye göre kaç puan artırdığını ya da azalttığını hesaplar. "
                            "Böylece model kapalı bir kutu olmaz; başvuran sonucu anlayabilir, uzman da kararı denetleyebilir. "
                            "SHAP modelin davranışını açıklar, neden-sonuç ilişkisini kanıtlamaz.")
                st.markdown("**LIME** aynı soruya ikinci bir yoldan bakar: bilgilerinizi biraz değiştirip modelin tepkisini "
                            "izler ve yalnızca sizin çevrenizde geçerli basit bir modelle hangi bilginin etkili olduğunu söyler. "
                            "İkisi aynı yönü gösteriyorsa açıklamaya daha çok güvenebiliriz. LIME grafiği **🔬 Detay** sekmesindedir.")

        with s_yap:
            st.subheader("🏋️ Kredi koçunuz")
            plan_gorev = gorevleri_hesapla(degerler, s["kart_limiti"], s["hedef_oran"] if s["uyarlandi"] else None)
            if not plan_gorev:
                st.markdown("Modele göre şu an riskinizi belirgin biçimde düşürecek bir görev yok. Düzeninizi koruyun.")
            else:
                st.caption("Görevleri işaretleyip riskinizin nasıl değiştiğini görün.")
                yapilan = {}
                adet = 0
                for i, g in enumerate(plan_gorev, 1):
                    if st.checkbox(f"Görev {i}: {g.baslik} (−{g.dusus_puan:.1f} puan)", key=f"g{g.kod}{hash(degerler)}"):
                        yapilan.update(g.degisiklik)
                        adet += 1
                st.progress(adet / len(plan_gorev), text=f"{adet}/{len(plan_gorev)} görev")
                koc_risk = koc.risk_hesapla(model, girdi, yapilan, duzelt)
                st.metric("Görevlerden sonra risk", f"%{koc_risk * 100:.1f}",
                          f"{(koc_risk - risk) * 100:+.1f} puan", delta_color="inverse")
                st.caption("Puanlar görevler sırayla yapıldığında geçerlidir; tek tek işaretlenirse farklı olabilir. "
                           "Model senaryosudur, banka onayı sözü değildir.")

            st.subheader("Öneri")
            hedef = hedef_bolge_esigi(karar, e_onay, e_red)
            oneriler = []
            if ozel.degisti and any(d.kod == "unutulan_kucuk_borc" for d in ozel.durumlar):
                oneriler = ["Gecikmiş küçük borcunuzu hemen kapatın; yumuşatılan öneri bu koşula bağlıdır."]
                st.warning(oneriler[0])
            elif ozel.degisti and karar == "Manuel İnceleme":
                oneriler = ["Yukarıdaki özel durum nedeniyle başvurunuz uzman tarafından incelenmelidir."]
                st.warning(oneriler[0])
            elif hedef is None:
                oneriler = ["Onayla bölgesindesiniz. Limit kullanımınızı ve ödeme alışkanlığınızı koruyun."]
                st.success(oneriler[0])
            else:
                hedef_ad, hedef_esik = hedef
                yollar = onay_yollari(model, girdi, hedef_esik, s["kart_limiti"], s["ort_borc"], duzelt)
                if yollar:
                    oneriler = [f"{y.ad}: {y.ozet()}" for y in yollar]
                    st.markdown(f'<div class="yol"><b>{yollar[0].ad}</b> (hedef: {hedef_ad})<br>{yollar[0].ozet()}</div>',
                                unsafe_allow_html=True)
                    if len(yollar) > 1:
                        with st.expander("Diğer yollar"):
                            for y in yollar[1:]:
                                st.markdown(f'<div class="yol"><b>{y.ad}</b><br>{y.ozet()}</div>', unsafe_allow_html=True)
                else:
                    oneriler = [f"Yalnızca borcu azaltıp ödemeyi artırarak {hedef_ad} bölgesine geçmek mümkün görünmüyor. "
                                "Gecikmesiz ödemeye devam edin."]
                    st.warning(oneriler[0])
                st.caption("Modele dayalı senaryodur; banka onayını garanti etmez.")

        def tl(x):
            return f"{x:,.0f}".replace(",", ".") + " TL"

        with s_kart:
            limit, borc, gelir = float(s["kart_limiti"]), float(s["ort_borc"]), float(s["aylik_gelir"])
            oran = turkiye_kurallari.asgari_oran(limit)
            k1, k2, k3 = st.columns(3)
            k1.metric(f"Asgari ödeme (%{oran * 100:.0f})", tl(borc * oran))
            k2.metric("Azami aylık faiz", f"%{turkiye_kurallari.azami_faiz(borc):.2f}")
            k3.metric("Yasal limit tavanı", tl(turkiye_kurallari.limit_tavani(gelir)))
            if s["ort_odeme"] < borc * oran:
                st.error(f"Ayda ödediğiniz {tl(s['ort_odeme'])}, asgari tutarın altında. Gecikme faizi işler ve kartınıza "
                         "kısıtlama gelebilir.")
            if limit > turkiye_kurallari.limit_tavani(gelir):
                st.info("Toplam kart limitiniz gelirinizin 4 katını aşıyor. BDDK'nın 24.12.2026 tarihli kararıyla gelir doğrulama "
                        "altyapısı 01.07.2027'ye kadar kurulacak; o tarihe kadar bir bankadaki 400.000 TL'ye kadar limitlerde "
                        "önceki uygulama sürebilir.")
            if borc > 0:
                asgari = turkiye_kurallari.asgari_odeme_senaryosu(borc, limit)
                st.markdown(f"**Yalnızca asgariyi öderseniz** (yeni harcama olmadan) 12 ay sonunda **{tl(asgari['Faiz ve vergi (TL)'].sum())}** "
                            f"faiz ve vergi ödemiş olursunuz; borcunuz yine **{tl(asgari['Kalan borç (TL)'].iloc[-1])}** kalır.")
                st.line_chart(asgari, x="Ay", y="Kalan borç (TL)")
            st.caption("Asgari ödeme: BDDK, 19.11.2026. Azami faiz: TCMB tavanı (banka daha düşük uygulayabilir); KKDF ve BSMV ayrıca "
                       "eklenir. Limit tavanı tüm bankalardaki kartların toplamı içindir (ilk yıl 2 kat). Asgari ödeme, faiz ve vade "
                       "25 Aralık 2026'da resmi BDDK/TCMB sayfalarıyla karşılaştırıldı; vergi oranları ikincil kaynaktandır. Hesap yaklaşıktır.")

        basvuru = [("Toplam kart limiti", tl(s["kart_limiti"])), ("Ort. aylık ekstre borcu", tl(s["ort_borc"])),
                   ("Aylık net gelir", tl(s["aylik_gelir"])), ("Mevcut aylık taksit", tl(s["mevcut_borc"])),
                   ("Talep edilen tutar", tl(s["istenen_tutar"])), ("Talep edilen vade", f"{s['vade']} ay"),
                   ("Gelir belgesi", "Var" if s["gelir_belgesi"] else "Yok"),
                   ("Findeks notu", str(int(s["findeks"])) if s["findeks"] > 0 else "Belirtilmedi")]
        gostergeler = [(ADLAR[c], f"%{v * 100:.0f}" if c.endswith("orani") else
                        f"{v:.0f}" if c in ("AGE", "gecikme_sayisi") else f"{v:.0f} ay")
                       for c, v in zip(OZELLIK_SIRASI, degerler)]
        st.download_button(
            "📄 PDF raporu indir",
            pdf_raporu(risk, karar, RENK[karar][0], e_onay, e_red, aciklama_metni(etki, girdi), oneriler, basvuru, gostergeler,
                       [f"{d.ad}: {d.aciklama}" for d in ozel.durumlar]),
            "karar_raporu.pdf", "application/pdf", on_click="ignore", width="stretch")

        with s_yap:
            with st.expander("📅 Gecikmesiz ödemeye devam edersem ne olur?"):
                gelecek = model.predict_proba(gecikmesiz_aylar(girdi))[:, 1]
                if duzelt:
                    gelecek = [duzelt(float(p)) for p in gelecek]
                seri = pd.DataFrame({"Ay": range(len(gelecek)), "Risk (%)": [round(float(p) * 100, 1) for p in gelecek]})
                st.line_chart(seri, x="Ay", y="Risk (%)")
                st.markdown(f"Bugün **%{seri['Risk (%)'][0]}**, 3 ay sonra **%{seri['Risk (%)'][3]}**, "
                            f"6 ay sonra **%{seri['Risk (%)'][6]}**.")
                st.caption("Bu bir tahmin değil, senaryodur: her ay gecikmesiz ödediğiniz, borç ve ödeme oranınızın "
                           "aynı kaldığı ve eski gecikmelerin en son silindiği varsayılır.")

            with st.expander("🗓️ Kaç ayda onay bölgesine girerim?"):
                p1, p2 = st.columns(2)
                plan_odeme = p1.number_input("Her ay ödeyeceğiniz tutar (TL)", min_value=0, step=500,
                                             value=int(max(s["ort_odeme"], s["ort_borc"] * 0.3)), key=f"po{hash(degerler)}")
                plan_harcama = p2.number_input("Her ay yeni kart harcamanız (TL)", min_value=0, step=500,
                                               value=int(s["ort_odeme"]), key=f"ph{hash(degerler)}")
                plan, ilk_ay = onay_plani(model, girdi, s["kart_limiti"], s["ort_borc"], plan_odeme, plan_harcama, e_onay, duzelt)
                if ilk_ay == 0:
                    st.success("Model riskiniz şu anda onay eşiğinin altında.")
                elif ilk_ay is not None:
                    st.success(f"Bu planla yaklaşık **{ilk_ay}. ayda** model onay bölgesine giriyorsunuz.")
                else:
                    st.warning("Bu planla 12 ay içinde onay bölgesine girilemiyor. Ödemeyi artırmayı ya da harcamayı azaltmayı deneyin.")
                st.line_chart(plan, x="Ay", y="Risk (%)")
                st.caption("Senaryodur, banka onayı sözü değildir: gecikme olmadığı, ödeme ve harcamanın sabit kaldığı "
                           "varsayılır; faiz hesaba katılmaz.")

        with s_dene:
            # --- Kendin dene
            with st.expander("🎚️ Kendin dene: borç ve ödeme değişirse risk nasıl değişir?"):
                l0 = float(girdi["limit_kullanim_orani"].iloc[0])
                o0 = float(girdi["odeme_orani"].iloc[0])
                ws1, ws2 = st.columns(2)
                yeni_l = ws1.slider("Limit kullanım oranı (%)", 0, 200, int(round(l0 * 100)), key=f"wl{hash(degerler)}") / 100
                yeni_o = ws2.slider("Ödeme oranı (%)", 0, 100, int(round(o0 * 100)), key=f"wo{hash(degerler)}") / 100
                yeni = girdi.assign(limit_kullanim_orani=yeni_l, odeme_orani=yeni_o)
                yeni_risk = float(model.predict_proba(yeni)[0, 1])
                if duzelt:
                    yeni_risk = duzelt(yeni_risk)
                c1, c2 = st.columns(2)
                c1.metric("Yeni risk", f"%{yeni_risk * 100:.1f}", f"{(yeni_risk - risk) * 100:+.1f} puan", delta_color="inverse")
                c2.metric("Yeni karar", karar_ver(yeni_risk, e_onay, e_red))

            with st.expander("🌍 Aynı profil, farklı popülasyon: Tayvan ve Türkiye karşılaştırması"):
                kiyas = []
                for ad, oran in (("Tayvan eğitim verisi (uyarlama yok)", None),
                                 (f"Türkiye, kredi kartı (%{kart_tr:.2f})", kart_tr / 100),
                                 (f"Türkiye, ihtiyaç kredisi (%{ihtiyac_tr:.2f})", ihtiyac_tr / 100)):
                    r = s["ham_risk"] if oran is None else taban_orani_duzelt(s["ham_risk"], EGITIM_TEMERRUT_ORANI, oran)
                    eo, er = esikleri_hesapla(oran)
                    kiyas.append({"Popülasyon": ad, "Risk (%)": round(r * 100, 1), "Onay eşiği (%)": round(eo * 100),
                                  "Karar": karar_ver(r, eo, er)})
                st.dataframe(pd.DataFrame(kiyas), hide_index=True)
                st.caption("Aynı kişi, temerrüt oranı düşük bir popülasyonda daha düşük riskli görünür; karar eşiği de buna göre yeniden hesaplanır. "
                           "Kişinin sıralaması (diğer müşterilere göre ne kadar riskli olduğu) her üç satırda da aynıdır.")

            with st.expander("Ne farklı olsaydı? (sabit senaryolar)"):
                st.dataframe(senaryolari_hesapla(degerler, e_onay, e_red, s["hedef_oran"] if s["uyarlandi"] else None), hide_index=True)

        with s_detay:
            with st.expander("🔬 Teknik detay: SHAP, LIME ve medyan referanslı etki"):
                st.caption("Pozitif değer: bu bilgi, tipik müşteriye göre riski artırıyor. LIME ve medyan referanslı etki, "
                           "popülasyon uyarlamasından önceki ham olasılığa göredir.")
                ozet_etken = xai.etken_ozeti(etki.rename(index=ADLAR))
                st.markdown("**Başlıca etkenler (açıklama yöntemine göre, olasılık katkısı):** riski artıran → "
                            + (", ".join(ozet_etken["riski_artiran"]) or "yok")
                            + "; riski azaltan → " + (", ".join(ozet_etken["riski_azaltan"]) or "yok"))
                g1, g2, g3 = st.columns(3)
                with g1:
                    st.markdown("**SHAP**")
                    try:
                        st.bar_chart(etki.rename(index=ADLAR), horizontal=True)
                    except ImportError:
                        st.info("SHAP için: pip install shap")
                with g2:
                    st.markdown("**LIME**")
                    try:
                        lime = lime_hesapla(degerler)
                        for kod, ad in ADLAR.items():
                            lime = lime.rename(index=lambda x: x.replace(kod, ad))
                        st.bar_chart(lime, horizontal=True)
                    except ImportError:
                        st.info("LIME için: pip install lime")
                with g3:
                    st.markdown("**Medyan referanslı etki**")
                    st.bar_chart(medyan_etki_hesapla(degerler).rename(index=ADLAR), horizontal=True)
                st.markdown("**Modele giren özellikler**")
                st.dataframe(girdi.rename(columns=ADLAR), hide_index=True)

# ------------------------------------------------------------------ Banka
def tl_yaz(x):
    return f"{x:,.0f}".replace(",", ".") + " TL"


BANKA_SITELERI = {
    "Ziraat Bankası": "https://www.ziraatbank.com.tr", "Halkbank": "https://www.halkbank.com.tr",
    "VakıfBank": "https://www.vakifbank.com.tr", "Türkiye İş Bankası": "https://www.isbank.com.tr",
    "Garanti BBVA": "https://www.garantibbva.com.tr", "Akbank": "https://www.akbank.com",
    "Yapı Kredi": "https://www.yapikredi.com.tr", "QNB": "https://www.qnb.com.tr",
    "DenizBank": "https://www.denizbank.com", "TEB": "https://www.teb.com.tr", "ING": "https://www.ing.com.tr",
    "Enpara.com": "https://www.enpara.com", "Odeabank": "https://www.odeabank.com.tr"}


def teklif_kartlari(tablo):
    """En düşük faizli üç banka ve en pahalı seçeneğe göre fark."""
    en_pahali = tablo["Toplam geri ödeme (TL)"].max()
    st.markdown("**En uygun 3 teklif**")
    for sira, (sutun, (_, r)) in enumerate(zip(st.columns(3), tablo.head(3).iterrows())):
        with sutun.container(border=True):
            st.markdown(f"{('🥇', '🥈', '🥉')[sira]} **{r['Banka']}** · aylık %{r['Aylık faiz (%)']:.2f}")
            st.markdown(f"### {tl_yaz(r['Aylık taksit (TL)'])}")
            st.caption(f"aylık taksit · toplam {tl_yaz(r['Toplam geri ödeme (TL)'])}")
            fark = en_pahali - r["Toplam geri ödeme (TL)"]
            if fark > 0:
                st.caption(f"En pahalı seçeneğe göre **{tl_yaz(fark)}** daha az")
            if r["Banka"] in BANKA_SITELERI:
                st.link_button("Banka sitesi ↗", BANKA_SITELERI[r["Banka"]], width="stretch")


def kredi_hesaplayici(s):
    st.subheader("🧮 Kredi hesaplama")
    simgeler = {"İhtiyaç": "🛋️ İhtiyaç", "Konut": "🏠 Konut", "Taşıt": "🚗 Taşıt"}
    tur = st.segmented_control("Kredi türü", kredi_hesaplama.TURLER, default="İhtiyaç", format_func=simgeler.get,
                               key="kredi_turu", label_visibility="collapsed", width="stretch") or "İhtiyaç"
    with st.container(border=True):
        deger_siniri, vade_siniri = None, None
        if tur == "Konut":
            k1, k2 = st.columns(2)
            deger = k1.number_input("Konutun değeri (TL)", min_value=100_000, value=4_000_000, step=100_000, key="konut_deger")
            enerji = k2.selectbox("Enerji sınıfı", kredi_hesaplama.ENERJI_SINIFLARI, index=2, key="konut_enerji")
            deger_siniri, vade_siniri = kredi_hesaplama.konut_siniri(deger, enerji)
            vadeler, varsayilan_tutar, varsayilan_vade = (12, 120), 1_000_000, 120
        elif tur == "Taşıt":
            k1, k2 = st.columns(2)
            deger = k1.number_input("Aracın fatura / kasko değeri (TL)", min_value=50_000, value=900_000, step=50_000,
                                    key="tasit_deger")
            elektrikli = k2.checkbox("Yerli üretim elektrikli araç", key="tasit_elektrikli")
            deger_siniri, vade_siniri = kredi_hesaplama.tasit_siniri(deger, elektrikli)
            if not vade_siniri:
                st.error("Bu değerdeki araç için yasal olarak taşıt kredisi kullandırılamaz.")
                return
            vadeler, varsayilan_tutar, varsayilan_vade = (3, 48), 200_000, 24
        else:
            vadeler, varsayilan_tutar, varsayilan_vade = (3, 36), 100_000, 24
        t1_, t2_ = st.columns([2, 1])
        tutar = t1_.number_input("Kredi tutarı (TL)", min_value=1000, value=varsayilan_tutar, step=5000, key=f"tutar_{tur}")
        vade = t2_.number_input("Vade (ay)", min_value=vadeler[0], max_value=vadeler[1], value=varsayilan_vade,
                                key=f"vade_{tur}")
        if tur == "İhtiyaç":
            vade_siniri = kredi_hesaplama.ihtiyac_siniri(tutar)
        else:
            st.caption(f"Bu değer için en fazla **{tl_yaz(deger_siniri)}** kredi, en fazla **{vade_siniri} ay** vade.")
        if deger_siniri is not None and tutar > deger_siniri:
            st.error(f"En fazla {tl_yaz(deger_siniri)} kredi çekebilirsiniz; kalanı peşin ödenmeli.")
            return
        if vade > vade_siniri:
            st.error(f"Bu tutar için yasal azami vade {vade_siniri} ay.")
            return
        tablo = kredi_hesaplama.karsilastir(tur, tutar, int(vade))
        banka = st.selectbox("Banka (en düşük faizden yükseğe)", list(tablo["Banka"]), key=f"banka_{tur}")
        secili = tablo[tablo["Banka"] == banka].iloc[0]
        m1, m2, m3 = st.columns([1.1, 0.8, 1.4])
        m1.metric("Aylık taksit", tl_yaz(secili["Aylık taksit (TL)"]))
        m2.metric("Aylık faiz", f"%{secili['Aylık faiz (%)']:.2f}")
        m3.metric("Toplam geri ödeme", tl_yaz(secili["Toplam geri ödeme (TL)"]))
        if deger_siniri is not None:
            st.metric("Gereken peşinat", tl_yaz(deger - tutar))
        if s and s["aylik_gelir"] > 0:
            yuk = (s["mevcut_borc"] + secili["Aylık taksit (TL)"]) / s["aylik_gelir"]
            (st.warning if yuk > 0.5 else st.success)(
                f"Başvurunuzdaki gelire göre taksit yükünüz %{yuk * 100:.0f} olur"
                + (": gelirin yarısını aşıyor, onay almak zorlaşır." if yuk > 0.5 else "."))
    teklif_kartlari(tablo)
    with st.expander("💰 Gelirime göre en fazla ne kadar çekebilirim?"):
        g1, g2 = st.columns(2)
        gelir = g1.number_input("Aylık net gelir (TL)", min_value=0, value=int(s["aylik_gelir"]) if s else 40_000,
                                step=1000, key="hesap_gelir")
        mevcut = g2.number_input("Mevcut aylık taksitler (TL)", min_value=0, value=int(s["mevcut_borc"]) if s else 0,
                                 step=500, key="hesap_mevcut")
        azami = kredi_hesaplama.gelire_gore_azami(tur, gelir, mevcut, float(secili["Aylık faiz (%)"]), int(vade), deger_siniri)
        st.metric(f"{banka}, {int(vade)} ay", tl_yaz(azami // 1000 * 1000))
        st.caption("Toplam taksitin gelirin yarısını aşmaması varsayımıyla yaklaşık tutardır; banka onayı değildir.")
    with st.expander(f"📊 Tüm bankaları karşılaştır ({len(tablo)})"):
        st.dataframe(tablo, width="stretch", hide_index=True)
    plan = bank_matching.odeme_plani(float(tutar), float(secili["Aylık faiz (%)"]), int(vade), kredi_hesaplama.VERGI[tur])
    with st.expander(f"📅 {banka} ödeme planı"):
        st.bar_chart(plan, x="Ay", y=["Anapara (TL)", "Faiz (TL)", "Vergi (TL)"])
        st.dataframe(plan, width="stretch", hide_index=True)
        st.download_button("⬇️ Ödeme planını indir", plan.to_csv(index=False), "odeme_plani.csv", "text/csv")
    st.caption(("Konut kredisinde KKDF ve BSMV yoktur. " if tur == "Konut" else "Taksitlere KKDF ve BSMV dahildir. ")
               + ("Faizler referans değerdir (kaynak sayfada kontrol tarihi yok); " if tur == "Taşıt" else "Faizler 26-30 Aralık 2026 tarihli referans değerlerdir; ")
               + "ekspertiz, sigorta ve masraflar dahil değildir. Kesin teklif için bankaya başvurun.")


with t2:
    s = st.session_state.get("s")
    b_hesap, b_uygun = st.tabs([BANKA_HESAP, BANKA_UYGUN], key="banka_sekme", on_change="rerun")
    with b_hesap:
        kredi_hesaplayici(s)

with b_uygun:
    if not s:
        st.info("Size özel ön uygunluk için **Başvuru** sekmesinde *⚖️ Karar Ver* düğmesine basın.")
    else:
        risk = s["risk"]
        karar = s["ozel"].nihai_karar
        st.subheader("Banka ön uygunluk ve maliyet karşılaştırması")
        st.info(
            "Bankaların gerçek onay kriterleri ve risk iştahı gizlidir. Bu tablo bir onay tahmini değildir. Model riski "
            "bankadan bağımsızdır; bankalar yalnızca yayımladıkları şartlar (yaş, belge, vade, taksit/gelir sınırı) ve "
            "referans faiz bakımından ayrışır. Ayrıca model kredi kartı temerrüdü verisiyle eğitildiği için ihtiyaç "
            "kredisi sonucu yalnızca bir ön değerlendirmedir."
        )
        m1, m2, m3 = st.columns(3)
        m1.metric("Risk", f"%{risk * 100:.1f}")
        m2.metric("Karar önerisi", karar)
        m3.metric("İstenen kredi", f"{s['istenen_tutar']:,.0f} TL".replace(",", "."), f"{s['vade']} ay", delta_color="off", delta_arrow="off")
        sonuclar = bank_matching.degerlendir(
            risk_olasiligi=risk,
            karar=karar,
            yas=int(s["yas"]),
            aylik_gelir=float(s["aylik_gelir"]),
            istenen_tutar=float(s["istenen_tutar"]),
            vade_ay=int(s["vade"]),
            mevcut_aylik_borc_odemesi=float(s["mevcut_borc"]),
            gelir_belgesi_var=s["gelir_belgesi"],
            findeks_notu=int(s["findeks"]) if s["findeks"] > 0 else None,
        )
        tablo = pd.DataFrame([{
            "Banka": r.banka,
            "Ön uygunluk": r.ihtimal,
            "Aylık taksit (TL)": None if pd.isna(r.taksit_tl) else round(r.taksit_tl),
            "Toplam geri ödeme (TL)": None if pd.isna(r.toplam_geri_odeme_tl) else round(r.toplam_geri_odeme_tl),
            "Vade (ay)": r.uygulanan_vade_ay,
            "Alabileceğiniz azami tutar (TL)": r.azami_tutar_tl,
            "Referans faiz (%)": r.faiz_yuzde,
            "Kaynak": {"resmi_site": "Bankanın sitesi", "ikincil_site": "İkincil kaynak",
                       "bulunamadi": "Kural bulunamadı"}.get(r.kaynak_durumu, r.kaynak_durumu),
        } for r in sonuclar])
        st.dataframe(tablo, width="stretch", hide_index=True)
        uygun = tablo[tablo["Ön uygunluk"] != "Uygun değil"]
        if len(uygun):
            gr1, gr2 = st.columns(2)
            gr1.markdown("**Aylık taksit (TL)**")
            gr1.bar_chart(uygun.set_index("Banka")["Aylık taksit (TL)"])
            gr2.markdown("**Toplam geri ödeme (TL)**")
            gr2.bar_chart(uygun.set_index("Banka")["Toplam geri ödeme (TL)"])
            st.caption("Yalnızca şartları sağlanan bankalar gösterilir. Taksitlere KKDF ve BSMV dahildir; masraf ve sigorta dahil değildir.")

        st.subheader("🧙 Kredi sihirbazı: hangi vadede en fazla ne kadar?")
        secenek = bank_matching.kredi_secenekleri(
            risk_olasiligi=risk, karar=karar, yas=int(s["yas"]), aylik_gelir=float(s["aylik_gelir"]),
            mevcut_aylik_borc_odemesi=float(s["mevcut_borc"]), gelir_belgesi_var=s["gelir_belgesi"],
            findeks_notu=int(s["findeks"]) if s["findeks"] > 0 else None)
        if karar == "Reddet":
            st.warning("Karar önerisi Reddet olduğu için tutar seçeneği gösterilmiyor. Başvuru sekmesindeki öneriler ve onay planına bakın.")
        elif secenek.empty:
            st.warning("Gelir, mevcut taksit, yaş veya belge şartları nedeniyle uygun bir seçenek bulunamadı.")
        else:
            st.dataframe(secenek, width="stretch", hide_index=True)
            st.caption("Taksit/gelir sınırı ve yasal vade kuralına göre hesaplanan üst sınırdır; bankanın vereceği limit farklı olabilir. "
                       "Faizler referans değerdir; KKDF ve BSMV dahil, masraflar hariçtir.")

        for r in sonuclar:
            if r.notlar:
                with st.expander(f"{r.banka}: notlar"):
                    for n in r.notlar:
                        st.write("- " + n)

        st.caption(
            "Referans faizler ikincil bir karşılaştırma sitesinden alınmış, tarihli (26-30 Aralık 2026, çoğunlukla 50.000 TL / 24 ay) ve günlük değişen "
            "değerlerdir; aylık oldukları varsayılmıştır. Taksitlere KKDF ve BSMV eklenmiştir; masraf ve sigorta dahil değildir. "
            "Azami tutar yalnızca taksit/gelir sınırına göre hesaplanır; bankanın vereceği limit farklı olabilir."
        )

# ------------------------------------------------------------------ Toplu tahmin
with t3:
    st.write("UCI veri seti sütunlarını içeren bir CSV yükleyin. Denemek için örnek dosyayı indirip aşağıya yükleyin.")
    st.download_button("⬇️ Örnek CSV (test verisinden 20 müşteri)",
                       df_test.drop(columns=[analiz.HEDEF]).head(20).to_csv(index=False), "ornek_toplu.csv", "text/csv")
    dosya = st.file_uploader("CSV dosyası", type="csv")
    if dosya:
        try:
            toplu = pd.read_csv(dosya)
            toplu["Risk"] = model.predict_proba(oransal_ozellikler(toplu))[:, 1]
        except KeyError as hata:
            st.error(f"Eksik sütun: {hata}")
        except (ValueError, TypeError):  # boş dosya, bozuk kodlama, sayı yerine metin
            st.error("Dosya okunamadı. Örnek CSV ile aynı biçimde, virgülle ayrılmış ve sayısal bir dosya yükleyin.")
        else:
            toplu["Karar"] = [karar_ver(p, ESIK_ONAY, ESIK_RED) for p in toplu["Risk"]]
            guven_tablo = katman_yukle().toplu(oransal_ozellikler(toplu), toplu["Risk"].to_numpy())
            toplu["Güven"] = guven_tablo["guven"].to_numpy()
            toplu["Tahmin kümesi"] = guven_tablo["kume"].to_numpy()
            toplu["Kapsam"] = guven_tablo["kapsam"].to_numpy()
            sayilar = toplu["Karar"].value_counts()
            for sutun, (ad, deger) in zip(st.columns(4), [
                    ("Başvuru", len(toplu)), ("🟢 Onayla", sayilar.get("Onayla", 0)),
                    ("🟡 Manuel İnceleme", sayilar.get("Manuel İnceleme", 0)), ("🔴 Reddet", sayilar.get("Reddet", 0))]):
                sutun.metric(ad, int(deger))
            st.bar_chart(sayilar.rename("Müşteri sayısı"), horizontal=True)
            st.markdown("**Sonuçlar** · en riskli başvuru en üstte")
            ozet = toplu[([c for c in ("ID",) if c in toplu.columns]) + ["Risk", "Karar", "Güven"]].sort_values(
                "Risk", ascending=False)
            st.dataframe(ozet.assign(Risk=ozet["Risk"] * 100), hide_index=True, width="stretch",
                         column_config={"Risk": st.column_config.ProgressColumn("Risk (%)", format="%.1f", min_value=0,
                                                                               max_value=100)})
            with st.expander("Tüm sütunlar"):
                st.dataframe(toplu)
            st.caption("Güven: modelin o satırda ne kadar emin olduğu (%90 güvenli konformal tahmin kümesi ve eğitim verisi kapsamı). "
                       "Risk Tayvan taban oranına kalibre ham olasılıktır.")
            st.download_button("Sonuçları indir", toplu.to_csv(index=False).encode("utf-8-sig"), "sonuclar.csv", "text/csv")

# ------------------------------------------------------------------ Model hakkında
with t4:
    st.subheader("Sistem nasıl işliyor?")
    adimlar = (("1 · Bilgiler", "Kart limiti, borç, ödeme, gecikme ve yaş; elle ya da ekstre görselinden."),
               ("2 · Risk modeli", "Kalibre Random Forest temerrüt olasılığını hesaplar."),
               ("3 · Türkiye uyarlaması", "Olasılık ve onay eşiği BDDK takip oranına göre ayarlanır."),
               ("4 · Karar ve kurallar", "Onayla, İncele ya da Reddet; özel durumlar ayrıca denetlenir."),
               ("5 · Açıklama", "SHAP nedenleri, kredi koçu, banka karşılaştırması ve asistan."))
    st.markdown('<div class="akis">' + "".join(f"<div><b>{b}</b>{m}</div>" for b, m in adimlar) + "</div>",
                unsafe_allow_html=True)

    st.subheader("❓ Sık sorulan sorular")
    sorular = {
        "Neden Tayvan verisi kullanıldı?":
            "Türkiye'de birey düzeyinde temerrüt bilgisi içeren, kamuya açık ve lisansı belli bir veri seti bulamadık; BDDK ve TBB "
            "yalnızca toplu istatistik yayımlıyor. Model davranışı UCI verisinden (30.000 kayıt, 2005) öğrenir, risk düzeyi ve "
            "onay eşiği BDDK takip oranına göre uyarlanır. Bu, davranış-temerrüt ilişkisinin Türkiye'de de benzer olduğu varsayımıdır.",
        "Yapay zekâ kararı kendisi mi veriyor?":
            "Hayır. Riski ve senaryo rakamlarını kendi eğittiğimiz model hesaplar. Büyük dil modeli (Gemini) yalnızca sonucu "
            "anlatmak, kredi karnesi yazmak ve ekstre görselini okumak için kullanılır; okunan tutarları kullanıcı onaylar.",
        "Neden Random Forest?":
            "XGBoost ile başarımı neredeyse aynı (ROC-AUC 0.769 ve 0.770) ve ikisi de Lojistik Regresyon'dan (0.752) iyi. "
            "Kalibre edilmiş Random Forest'ın verdiği olasılıklar gerçek temerrüt oranlarına yakın.",
        "Model cinsiyete göre ayrım yapıyor mu?":
            "Cinsiyet, eğitim ve medeni durum modele girdi olarak verilmez; yaş verilir. Grup bazında sonuçlar "
            "**⚙️ Diğer → Adalet** sekmesindedir. Girdi olmaması tek başına ayrım olmadığını kanıtlamaz.",
        "Gerçek bir bankada kullanılabilir mi?":
            "Bu hâliyle hayır. Güncel ve Türkiye'ye ait veriyle yeniden eğitilmesi, doğrulanması ve yasal incelemeden geçmesi gerekir. "
            "Akademik bir karar destek prototipidir.",
    }
    for soru_m, cevap_m in sorular.items():
        with st.expander(soru_m):
            st.markdown(cevap_m)

    st.subheader("Model nasıl çalışıyor?")
    st.write(
        "Model, kart limitinizin ne kadarını kullandığınız, ekstre borcunuzdan ne kadarını ödediğiniz ve ne kadar geciktiğiniz gibi "
        "**davranışlara** bakar. Tutarlar yerine oranlar kullanıldığı için para birimine bağımlı değildir. "
        f"Seçilen model: `{meta['model']}`.")
    st.subheader("Hangi makine öğrenmesi algoritmaları kullanıldı?")
    st.markdown("5 katlı çapraz doğrulama sonuçları (eğitim verisi):\n\n"
                "| Algoritma | Nasıl çalışır? | ROC-AUC | Brier |\n|---|---|---|---|\n"
                "| Lojistik Regresyon | Özellikleri ağırlıklandırıp toplar (temel model) | 0.752 | 0.139 |\n"
                "| Random Forest (ham) | Çok sayıda karar ağacının ortalaması | 0.769 | 0.135 |\n"
                "| XGBoost | Ağaçlar sırayla öncekinin hatasını düzeltir | 0.770 | 0.135 |")
    st.caption("Uygulamada kalibre edilmiş Random Forest kullanılır. XGBoost ile farkı istatistiksel olarak ayırt edilemez "
               "(`reports/model_karsilastirma.md`).")
    tm = meta["test_metrikleri"]
    with st.container(horizontal=True):
        for ad_m, anahtar_m in (("ROC-AUC", "roc_auc"), ("PR-AUC", "pr_auc"), ("KS", "ks"), ("Gini", "gini"), ("Brier", "brier")):
            st.metric(ad_m, f"{tm[anahtar_m]:.3f}", width=92)
    st.caption("Metrikler 6.000 kişilik test kümesinde, eşik ve model seçiminden bağımsız olarak bir kez hesaplanmıştır.")

    st.subheader("Hangi bilgi genel olarak en çok etkili?")
    shap_png = os.path.join(KOK, "reports", "global_shap.png")
    cal_png = os.path.join(KOK, "reports", "kalibrasyon.png")
    if os.path.exists(shap_png):
        st.image(shap_png)
        st.caption("Gecikme geçmişi riskin en güçlü göstergesidir; limit kullanımı ve ödeme oranı daha küçük, yaş en küçük etkiye sahiptir.")
    else:
        st.info("Grafik yok. Üretmek için: `python src/model_gorselleri.py`")

    st.subheader("Model ne kadar ayırt edici? (ROC ve karar bölgeleri)")
    r1, r2 = st.columns([1, 1.6])
    roc_png = os.path.join(KOK, "reports", "roc_egrisi.png")
    bolge_png = os.path.join(KOK, "reports", "karar_bolgeleri.png")
    if os.path.exists(roc_png):
        r1.image(roc_png)
    if os.path.exists(bolge_png):
        r2.image(bolge_png)
        r2.caption("Bölgeler artan risk sırasındadır. Türkiye uyarlamasında sınıf payları hedef orana göre ağırlıklandırılmıştır.")

    st.subheader("Olasılıklar ne kadar güvenilir? (kalibrasyon)")
    if os.path.exists(cal_png):
        st.image(cal_png, width=380)
    with st.container():
        st.write("Modelin verdiği olasılık gerçek temerrüt oranına yakınsa eğri köşegene yakın olur. "
                 "Eğri köşegenin hafif altında kaldığında model riski gerçeğinden biraz yüksek (temkinli) tahmin eder.")
        bolge = pd.DataFrame(meta["test_karar_bolgeleri"]).T
        bolge.index.name = "Karar bölgesi"
        bolge = bolge.rename(columns={"pay": "Müşteri payı", "temerrut_orani": "Gerçek temerrüt oranı"})
        st.dataframe(bolge.style.format("{:.1%}"))
        st.caption(f"Eşikler: Onayla < {ESIK_ONAY:.2f}, Reddet ≥ {ESIK_RED:.2f}. Eşik, eğitim verisinde 5 katlı çapraz doğrulamayla ve "
                   f"{meta['maliyetler']['yanlis_onay']}:{meta['maliyetler']['yanlis_ret']} maliyet varsayımıyla seçilmiştir.")

    st.subheader("Model nerede yanılıyor? (hata analizi)")
    y_test = df_test[analiz.HEDEF]
    st.dataframe(hata_analizi.karisiklik(y_test, p_test, ESIK_ONAY))
    ht = hata_analizi.grup_tablosu(y_test, p_test, X_test["gecikme_sayisi"], ESIK_ONAY)
    st.dataframe(ht.style.format({s_: "{:.0%}" for s_ in ("Temerrüt oranı", "Yakalanan temerrüt", "Yanlış alarm")}),
                 hide_index=True)
    yok, var = ht.iloc[1], ht.iloc[2]
    st.warning(f"**En önemli zayıflık:** model büyük ölçüde gecikme geçmişine bakıyor. Gecikmesi olmayanlarda temerrütlerin "
               f"yalnızca {yuzde(yok['Yakalanan temerrüt'] * 100)} yakalıyor; gecikmesi olanlarda ise ödeyenlerin "
               f"{yuzde(var['Yanlış alarm'] * 100, 'yonelme')} yanlış alarm veriyor. İyileştirme için gelir, borçluluk ve daha uzun "
               "ödeme geçmişi gibi ek veriler gerekir.")
    st.caption(f"Test verisi, onay eşiği {ESIK_ONAY:.2f} (Tayvan ölçeği). 'Riskli' = otomatik onay almayan.")

    st.subheader("Model ne zaman emin değil? (güven katmanı)")
    guven_png = os.path.join(KOK, "reports", "guven_analizi.png")
    if os.path.exists(guven_png):
        st.image(guven_png)
        st.caption("Tahmin kümesi her sınıf için ayrı ayrı %90 güvenle kurulur. Sol: test verisinde kapsama hedefe oturuyor. "
                   "Sağ: model 'net' dediğinde gerçek temerrüt oranı çok farklı, 'belirsiz' dediğinde ortada kalıyor "
                   "(`reports/guven_analizi.md`).")
    else:
        st.info("Grafik yok. Üretmek için: `python src/guven_analizi.py`")

    st.warning("Sınırlılık: Veri 2005 Tayvan kredi kartı müşterilerine aittir. Türkiye'deki ihtiyaç kredisi için doğrulanmış bir risk tahmini değildir; "
               "ayrıntı için `docs/model_notlari.md`.")

# ------------------------------------------------------------------ Maliyet
with t5:
    oran = st.slider("Yanlış onay, yanlış redden kaç kat pahalı?", 1, 10, 5)
    y = df_test[analiz.HEDEF].to_numpy()
    maliyet = pd.Series({e / 100: oran * ((p_test < e / 100) & (y == 1)).sum()
                         + ((p_test >= e / 100) & (y == 0)).sum() for e in range(5, 81)})
    st.line_chart(maliyet)
    st.write(f"Test verisinde en düşük maliyetli eşik: **{maliyet.idxmin():.2f}**")
    st.caption("Keşif amaçlıdır; uygulamanın eşiği eğitim verisinde seçilmiştir.")

# ------------------------------------------------------------------ Adalet
with t6:
    esik = st.slider("Karar eşiği", 0.05, 0.80, float(ESIK_ONAY), 0.01)
    tablo_adalet, ozet = analiz.adalet(df_test, p_test, esik)
    st.dataframe(ozet, hide_index=True)
    st.dataframe(tablo_adalet, hide_index=True)
    st.caption("Modelin girdileri arasında yaş vardır; cinsiyet, eğitim ve medeni durum yoktur.")

# ------------------------------------------------------------------ Türkiye
with t7:
    st.subheader("BDDK takip oranları (güncel)")
    bt = bddk_takip_tablosu()
    cols = st.columns(len(bt))
    ad = {"kredi_karti": "Kredi kartı", "ihtiyac_kredisi": "İhtiyaç kredisi", "sektor_ortalamasi": "Sektör ortalaması"}
    for c, (_, r) in zip(cols, bt.iterrows()):
        c.metric(ad.get(r["urun"], r["urun"]), f"%{r['takip_orani_yuzde']:.2f}", f"{r['tarih']}", delta_color="off", delta_arrow="off")
    st.caption("Kaynak: BDDK verileri, haber sitesi aktarımıyla (resmi bültenle teyit edilmeli). Kredi kartı ve ihtiyaç kredisi oranları, "
               "Başvuru sekmesindeki Türkiye senaryosunun hedef temerrüt oranıdır ve karar eşiklerini belirler.")
    duy_png = os.path.join(KOK, "reports", "duyarlilik_analizi.png")
    if os.path.exists(duy_png):
        st.subheader("Hedef oran varsayımı sonucu ne kadar etkiler?")
        st.image(duy_png)
        st.caption("Onay eşiği hedef orana neredeyse duyarsızdır; oran arttıkça Manuel İnceleme ve Reddet bölgeleri büyür "
                   "(`reports/duyarlilik_analizi.md`).")
    tbb = pd.read_csv(os.path.join(KOK, "data", "external", "tbb_takip.csv"))
    st.subheader("Yasal takibe giren kişi sayısı (aylık)")
    st.line_chart(tbb.set_index("donem")[["kredi_karti_takip_kisi", "bireysel_kredi_takip_kisi"]])
    st.caption("TBB Risk Merkezi verileri, haber sitesi (alomaliye.com) aktarımıyla. Yalnızca bağlam içindir; "
               "model bu verilerle eğitilmemiştir. Hedef temerrüt oranı olarak yalnızca yukarıdaki BDDK takip oranları kullanılır.")

# ------------------------------------------------------------------ Rehber
with t_rehber:
    st.subheader("📖 Bu uygulama nasıl kullanılır?")
    st.markdown(rehber.GIRIS)
    for no, (baslik, govde) in enumerate(rehber.BOLUMLER):
        with st.expander(baslik, expanded=no == 0):
            st.markdown(govde)
    with st.container(horizontal=True):
        st.button("📝 Hemen dene", type="primary", on_click=sekmeye_git, args=(SEKMELER[0],), key="rehber_dene")
        st.download_button("⬇️ Kılavuzu indir", rehber.metin(), "kredi_pusulasi_kilavuzu.md")

# ------------------------------------------------------------------ Asistan (sağ üstte açılır)
@st.fragment
def asistan_penceresi():
    s = st.session_state.get("s")
    with st.container(horizontal=True, vertical_alignment="center"):
        st.image(ASISTAN_RESMI, width=52)
        st.markdown("**Kredi asistanı**  \nSize nasıl yardımcı olabilirim?", width="content")
    anahtar = gemini_anahtari()
    girdi = s["girdi"] if s else None
    duzelt = risk_duzeltici(s) if s else None
    kimlik = (tuple(float(x) for x in girdi.iloc[0]), round(s["risk"], 6)) if s else None
    if "sohbet" not in st.session_state or st.session_state.get("sohbet_kimlik") != kimlik:  # yeni sonuç, yeni sohbet
        st.session_state["sohbet_kimlik"] = kimlik
        st.session_state["sohbet"] = []
        st.session_state["ses_bekliyor"] = False
    basit = st.toggle("🧒 Basit anlat", key="basit_anlat", help="Yapay zekâ cevapları terimsiz ve kısa olur.")
    hazir = None
    with st.container(horizontal=True):
        for ornek in asistan.oneri_sorular([q for q, _ in st.session_state["sohbet"]], bool(s)):
            if st.button(ornek):
                hazir = ornek
    kutu = st.container(height=250)  # cevap, yazma ve ses alanının hemen üstünde görünsün
    with kutu:
        if not st.session_state["sohbet"]:
            st.chat_message("assistant", avatar=ASISTAN_RESMI).write(
                "Merhaba! Sonucunuzu anlatabilir ya da \"ya şöyle yaparsam?\" senaryolarını hesaplayabilirim." if s else
                "Merhaba! Kredi kartı, Findeks ya da kredi kurallarıyla ilgili sorabilirsiniz. Size özel cevap için "
                "Başvuru bölümünde ⚖️ Karar Ver'e basın.")
        for q, c in st.session_state["sohbet"]:
            st.chat_message("user").write(q)
            st.chat_message("assistant", avatar=ASISTAN_RESMI).markdown(c)
    yon_yeri = st.empty()  # cevapla ilgili bölüme götüren düğme
    onay = st.container()  # sesten yazılan metin burada, sohbetin hemen altında görünür
    soru = st.chat_input("Bir soru yazın", max_chars=500) or st.session_state.pop("gonderilecek", None) or hazir
    if anahtar:
        ses = st.audio_input("🎙️ Ya da sesli sorun (kayıt Google Gemini'ye gönderilir)")
        if ses and st.session_state.get("son_ses") != hash(ses.getvalue()):  # aynı kaydı bir kez işle
            st.session_state["son_ses"] = hash(ses.getvalue())
            if st.session_state.get("yz_sayisi", 0) >= 15:
                kutu.warning("Bu oturumdaki yapay zekâ hakkı doldu; sorunuzu yazabilirsiniz.")
            elif ses.size > 5 * 1024 * 1024:
                kutu.warning("Kayıt çok uzun; daha kısa bir soru kaydedin.")
            else:
                with kutu, st.spinner("Sesiniz yazıya dökülüyor..."):
                    metin, ses_hatasi = yapay_zeka.sesi_yaziya(ses.getvalue(), anahtar)
                st.session_state["yz_sayisi"] = st.session_state.get("yz_sayisi", 0) + 1
                if ses_hatasi:
                    kutu.warning(f"Ses anlaşılamadı ({ses_hatasi}); sorunuzu yazabilirsiniz.")
                elif not metin:
                    kutu.warning("Kayıtta bir soru duyulamadı; tekrar deneyin ya da yazın.")
                else:
                    st.session_state["ses_metni"] = metin
                    st.session_state["ses_bekliyor"] = True
    if st.session_state.get("ses_bekliyor"):
        with onay, st.form("ses_onayi"):
            st.text_area("📝 Sesinizden yazıya (yanlış yer varsa düzeltin)", key="ses_metni", max_chars=500, height=80)
            with st.container(horizontal=True):
                st.form_submit_button("📨 Gönder", type="primary", on_click=sesli_soru_gonder)
                st.form_submit_button("Vazgeç", on_click=sesli_soru_sil)
    if soru:
        with kutu:
            st.chat_message("user").write(soru)
            bekleme = st.empty()
            bekleme.caption("⏳ Yanıt hazırlanıyor...")
        baglam = baglam_olustur(s, basit) if s else {"durum": "henüz sonuç hesaplanmadı", "basit_anlat": basit}
        hak = st.session_state.get("yz_sayisi", 0)  # herkese açık demoda kota tükenmesin
        senaryo = senaryo_sorusu.cozumle(soru, girdi, s["kart_limiti"], s["ort_borc"]) if s else None
        if senaryo:  # rakamı risk modeli hesaplar, dil modeline bırakılmaz
            once = koc.risk_hesapla(model, girdi, {}, duzelt) * 100
            sonra = koc.risk_hesapla(model, girdi, senaryo[1], duzelt) * 100
            # 1 puandan küçük oynamalar modelin gürültüsüdür; yön olarak sunulmaz
            yon = "düşer" if sonra <= once - 1 else "yükselir" if sonra >= once + 1 else "belirgin değişmez"
            cevap, yz, hata = (f"**Senaryo: {senaryo[0]}.** Model riski %{once:.1f} → %{sonra:.1f} ({yon}). "
                               "Bu bir benzetimdir; banka onayı sözü değildir."), False, None
            simdiki = ""
            if "odeme_orani" in senaryo[1]:
                tutar = f"{s['ort_odeme']:,.0f}".replace(",", ".")
                simdiki = f"\n\nŞu an formda ayda ortalama **{tutar} TL** ödediğinizi belirttiniz."
            if basit:
                etki = {"düşer": "Bu iyi: ödeyememe ihtimaliniz azalır.", "yükselir": "Dikkat: ödeyememe ihtimaliniz artar.",
                        "belirgin değişmez": "Yani pek bir şey değişmez."}[yon]
                cevap = (f"**{senaryo[0][:1].upper() + senaryo[0][1:]}** olursa: sizin gibi 100 kişiden ödeyemeyen sayısı yaklaşık "
                         f"**{round(once)}** iken **{round(sonra)}** olur. {etki} (Bu bir tahmindir.)")
                if round(once) == round(sonra):
                    cevap = (f"**{senaryo[0][:1].upper() + senaryo[0][1:]}** olursa pek bir şey değişmez: sizin gibi 100 kişiden "
                             f"ödeyemeyen sayısı yine yaklaşık **{round(once)}** olur. (Bu bir tahmindir.)")
            cevap += simdiki
        else:
            cevap, yz, hata = asistan.cevapla(soru, baglam, anahtar if hak < 15 else None,
                                             gecmis=[(q, c) for q, c in st.session_state["sohbet"]])
        st.session_state["yz_sayisi"] = hak + int(yz)
        if hata:
            cevap += f"\n\n_Yapay zekâya ulaşılamadı ({hata}); hazır cevap gösteriliyor._"
        elif anahtar and hak >= 15 and not senaryo:
            cevap += "\n\n_Bu oturumdaki yapay zekâ soru hakkı doldu; hazır cevap gösteriliyor._"
        st.session_state["sohbet"].append((soru, cevap))
        bekleme.empty()
        with kutu:
            st.chat_message("assistant", avatar=ASISTAN_RESMI).markdown(cevap)
    yon = asistan.yonlendirme(st.session_state["sohbet"][-1][0]) if st.session_state["sohbet"] else None
    if yon and yon_yeri.button(yon[1], key="yonlendir", on_click=sekmeye_git, args=YONLER[yon[0]], width="stretch"):
        st.rerun(scope="app")  # sekmeler asistan parçasının dışında
    if s:
        st.caption("İpucu: *\"Her ay 8000 TL ödersem ne olur?\"* ya da *\"6 ay zamanında ödersem?\"* diye sorabilirsiniz.")
    if anahtar:
        st.caption("Sorunuz, son mesajlarınız ve varsa sonuç özetiniz Google Gemini'ye gönderilir. Ad, kimlik ya da hesap "
                   "bilgisi yazmayın. Cevaplar hatalı olabilir.")
    else:
        st.caption("Hazır cevap modu: temel soruları yanıtlar.")
    if st.session_state["sohbet"]:
        st.button("🗑️ Sohbeti temizle", on_click=lambda: st.session_state.update(sohbet=[]))
        st.download_button("💾 Sohbeti indir", "\n\n".join(f"Soru: {q}\nCevap: {c}" for q, c in st.session_state["sohbet"]),
                           file_name="kredi_asistani_sohbet.txt")


with st.container(key="ust_araclar", horizontal=True):
    with st.popover("👤 " + st.session_state.get("kullanici", "Giriş")):
        giris_paneli()
    with st.container(key="asistan_kutu", width="content"), st.popover("Asistana sor"):
        asistan_penceresi()

# ------------------------------------------------------------------ Alt bilgi
st.markdown("""
<div class="altbilgi">
  <div><b>Kredi Pusulası</b>Bitirme projesi kapsamında geliştirilen akademik karar destek prototipidir. Hiçbir bankayla bağlantısı
    yoktur; gerçek bir kredi başvurusu ya da onayı değildir.</div>
  <div><b>Veri ve model</b>UCI Taiwan kredi kartı verisi (2005) ile eğitilmiş, BDDK takip oranıyla Türkiye'ye uyarlanmış model.</div>
  <div><b>Faiz ve kurallar</b>Faizler tarihli referans değerlerdir ve değişebilir. Kesin teklif için bankanıza başvurun.</div>
</div>
""", unsafe_allow_html=True)
