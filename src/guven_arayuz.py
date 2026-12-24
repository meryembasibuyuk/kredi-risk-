"""Streamlit için güven kartı. app.py'ye iki satırla eklenir (bkz. docs/guven_katmani.md)."""
import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from guven import ALFA_VARSAYILAN, GuvenKatmani, GuvenSonucu  # noqa: E402

RENKLI_SEVIYE = {"Yüksek": "🟢 Yüksek", "Orta": "🟡 Orta", "Düşük": "🔴 Düşük"}


@st.cache_resource(show_spinner=False)
def katman_yukle() -> GuvenKatmani:
    return GuvenKatmani.egitimden_kur()


# Konformal küme davranış benzerliğini söyler; risk düşükken "temerrüt bekleniyor" demek yanlış anlaşılır.
KUME_ANLATIMI = {
    (0,): "Davranışlarınız ağırlıklı olarak ödemesini aksatmayan müşterilere benziyor.",
    (1,): "Davranışlarınızda, temerrüde düşen müşterilerde görülen bir örüntü var; bu, temerrüde düşeceğiniz anlamına gelmez.",
    (0, 1): "Model davranışlarınızı iki gruptan birine net olarak ayıramıyor.",
}


def guven_karti(girdi_df, ham_risk: float, hedef_oran: float | None = None,
                alfa: float = ALFA_VARSAYILAN) -> GuvenSonucu:
    """Güven kartını çizer ve GuvenSonucu döndürür (karar için `guvenli_karar`a verilebilir).

    ham_risk: modelin ham (Tayvan oranına kalibre) olasılığı. hedef_oran: Türkiye modunda 0-1 arası oran, aksi halde None.
    """
    s = katman_yukle().degerlendir(girdi_df, ham_risk, hedef_oran=hedef_oran, alfa=alfa)
    st.markdown("#### Bu sonuca ne kadar güvenilir?")
    c1, c2, c3 = st.columns(3)
    c1.metric("Güven seviyesi", RENKLI_SEVIYE[s.guven_seviyesi])
    c2.metric("Benzer müşterilerde oran", f"%{s.gozlenen_oran * 100:.1f}",
              f"%95 aralık: %{s.aralik_alt * 100:.1f} - %{s.aralik_ust * 100:.1f}", delta_color="off", delta_arrow="off")
    c3.metric("Profil kapsamı", s.kapsam)
    anlatim = KUME_ANLATIMI.get(s.tahmin_kumesi, s.aciklama)
    st.caption(f"{anlatim} Aralık, modelin olasılığına en yakın {s.benzer_sayisi} eğitim müşterisinin "
               "gerçek temerrüt oranından hesaplanır.")
    for not_ in s.kapsam_notlari:
        st.warning(not_)
    return s
