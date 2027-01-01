"""Doğrulama kodunu e-posta ile gönderir (SMTP, standart kütüphane).

Gönderici hesabın bilgileri koda yazılmaz; Streamlit Secrets ya da ortam değişkeninden okunur:
EPOSTA_ADRES ve EPOSTA_SIFRE (Gmail için normal parola değil, "uygulama şifresi").
"""
from __future__ import annotations

import smtplib
import ssl
from email.message import EmailMessage

SUNUCU, PORT = "smtp.gmail.com", 465


class EpostaHatasi(RuntimeError):
    pass


def kod_gonder(alici: str, kod: str, amac: str, adres: str, sifre: str) -> None:
    ileti = EmailMessage()
    ileti["From"] = f"Kredi Pusulası <{adres}>"
    ileti["To"] = alici
    ileti["Subject"] = f"Kredi Pusulası doğrulama kodu: {kod}"
    ileti.set_content(
        f"Merhaba,\n\n{amac} için doğrulama kodunuz: {kod}\n\nKod 10 dakika geçerlidir. Bu isteği siz yapmadıysanız "
        "bu e-postayı yok sayabilirsiniz.\n\nKredi Pusulası (akademik bitirme projesi)")
    try:
        with smtplib.SMTP_SSL(SUNUCU, PORT, timeout=15, context=ssl.create_default_context()) as s:
            s.login(adres, sifre.replace(" ", ""))  # Google uygulama şifresini boşluklu gösterir
            s.send_message(ileti)
    except (smtplib.SMTPException, OSError, UnicodeError) as hata:
        raise EpostaHatasi("E-posta gönderilemedi. Adresi kontrol edip biraz sonra tekrar deneyin.") from hata
