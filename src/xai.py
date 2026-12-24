"""Güncel model için SHAP ve LIME açıklamaları."""
from __future__ import annotations

import numpy as np
import pandas as pd


def _tek_satir_df(girdi: pd.DataFrame | pd.Series) -> pd.DataFrame:
    if isinstance(girdi, pd.Series):
        return girdi.to_frame().T
    if not isinstance(girdi, pd.DataFrame) or len(girdi) == 0:
        raise ValueError("Açıklama için en az bir satır içeren girdi gerekli.")
    return girdi.iloc[[0]]


def shap_etkileri(model, girdi: pd.DataFrame | pd.Series, referans: pd.DataFrame, donustur=None) -> pd.Series:
    """donustur: olasılığa uygulanacak uyarlama (ör. Türkiye taban oranı); katkılar ekrandaki riskle aynı ölçekte olur."""
    import shap

    x_df = _tek_satir_df(girdi)
    ornek_sayisi = min(100, len(referans))
    if ornek_sayisi == 0:
        raise ValueError("SHAP arka planı için referans veri boş olamaz.")

    arka = referans.sample(ornek_sayisi, random_state=42)
    def f(x):
        p = model.predict_proba(pd.DataFrame(x, columns=x_df.columns))[:, 1]
        return p if donustur is None else np.array([donustur(float(v)) for v in p])

    deger = shap.Explainer(f, arka)(x_df).values[0]
    return pd.Series(deger, index=x_df.columns, name="SHAP")


def lime_etkileri(model, girdi: pd.DataFrame | pd.Series, referans: pd.DataFrame) -> pd.Series:
    from lime.lime_tabular import LimeTabularExplainer

    x_df = _tek_satir_df(girdi)
    if len(referans) == 0:
        raise ValueError("LIME açıklaması için referans veri boş olamaz.")

    f = lambda x: model.predict_proba(pd.DataFrame(x, columns=x_df.columns))
    aciklayici = LimeTabularExplainer(
        referans.to_numpy(float),
        feature_names=list(x_df.columns),
        mode="classification",
        random_state=42,
    )
    kac_ozellik = min(6, x_df.shape[1])
    sonuc = aciklayici.explain_instance(x_df.to_numpy(float)[0], f, num_features=kac_ozellik)
    return pd.Series(dict(sonuc.as_list()), name="LIME")


def etken_ozeti(katki: pd.Series, top_n: int = 3) -> dict[str, list[str]]:
    """Katkı serisinden riski artıran ve azaltan başlıca etkenleri sade listeler olarak üretir."""
    temiz = pd.to_numeric(katki, errors="coerce").dropna()
    artiran = [
        f"{k} (+{v:.3f})"
        for k, v in temiz[temiz > 0].sort_values(ascending=False).head(top_n).items()
    ]
    azaltan = [
        f"{k} ({v:.3f})"
        for k, v in temiz[temiz < 0].sort_values(ascending=True).head(top_n).items()
    ]
    return {
        "riski_artiran": artiran,
        "riski_azaltan": azaltan,
    }
