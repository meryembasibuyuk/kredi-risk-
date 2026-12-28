"""Tek kişilik tahminlerde paralel çalışmanın ek yükünü kapatır; sonuçlar değişmez, yanıt hızlanır."""


def tek_is_parcacigi(model):
    """Kalibre modelin içindeki ormanların n_jobs değerini 1 yapar."""
    for kalibre in getattr(model, "calibrated_classifiers_", []):
        if hasattr(kalibre.estimator, "n_jobs"):
            kalibre.estimator.n_jobs = 1
    return model
