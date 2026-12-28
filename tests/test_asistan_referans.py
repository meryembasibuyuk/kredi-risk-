import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import asistan  # noqa: E402


def test_model_dogrulanmis_metne_dayanir_ve_hata_notu_gecmise_gitmez(monkeypatch):
    giden = {}

    def sahte(govde, anahtar, sure=20):
        giden.update(govde)
        return "tamam", None

    monkeypatch.setattr(asistan, "gemini_iste", sahte)
    asistan.cevapla("Asgari ödeme nedir?", {}, "x", gecmis=[("s", "cevap\n\n_Yapay zekâya ulaşılamadı (x)_")])
    talimat = giden["systemInstruction"]["parts"][0]["text"]
    assert "REFERANS: Asgari ödeme" in talimat
    assert giden["contents"][1]["parts"][0]["text"] == "cevap"
    asistan.cevapla("Mars'ta hava nasıl olacak yarın", {}, "x")
    assert "\nREFERANS:" not in giden["systemInstruction"]["parts"][0]["text"]
