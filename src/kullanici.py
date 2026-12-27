"""Basit kullanıcı girişi ve başvuru geçmişi (SQLite, standart kütüphane).

Parolalar düz metin saklanmaz: her kullanıcı için rastgele tuz ve PBKDF2-HMAC-SHA256 kullanılır.
Bu bir akademik prototip düzeyidir; gerçek bir bankada kimlik doğrulama için merkezi kimlik
sağlayıcı (OAuth/OIDC), çok faktörlü doğrulama ve KVKK uyumlu saklama gerekir.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime, timezone

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
VARSAYILAN_DB = os.path.join(KOK, "data", "kullanicilar.db")
TUR_SAYISI = 200_000
AZAMI_DENEME = 5
KILIT_SANIYE = 5 * 60
KULLANICI_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")


class KullaniciHatasi(ValueError):
    pass


def _baglan(db_yolu: str) -> sqlite3.Connection:
    klasor = os.path.dirname(db_yolu)
    if klasor:
        os.makedirs(klasor, exist_ok=True)
    con = sqlite3.connect(db_yolu)
    con.execute("CREATE TABLE IF NOT EXISTS kullanici (ad TEXT PRIMARY KEY, tuz BLOB NOT NULL, ozet BLOB NOT NULL, olusturma TEXT NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS gecmis (id INTEGER PRIMARY KEY AUTOINCREMENT, ad TEXT NOT NULL, zaman TEXT NOT NULL, "
                "risk REAL NOT NULL, model_karari TEXT NOT NULL, nihai_karar TEXT NOT NULL, ozet TEXT NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS deneme (ad TEXT PRIMARY KEY, sayi INTEGER NOT NULL, kilit REAL NOT NULL)")
    return con


def _parola_denetle(parola: str) -> None:
    if len(parola) < 8 or not any(c.isalpha() for c in parola) or not any(c.isdigit() for c in parola):
        raise KullaniciHatasi("Parola en az 8 karakter olmalı ve hem harf hem rakam içermeli.")


def _ozet(parola: str, tuz: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", parola.encode("utf-8"), tuz, TUR_SAYISI)


def kayit_ol(ad: str, parola: str, db_yolu: str = VARSAYILAN_DB) -> None:
    ad = ad.strip()
    if not KULLANICI_RE.match(ad):
        raise KullaniciHatasi("Kullanıcı adı 3-32 karakter olmalı (harf, rakam, _ . -).")
    _parola_denetle(parola)
    tuz = secrets.token_bytes(16)
    con = _baglan(db_yolu)
    try:
        with con:
            con.execute("INSERT INTO kullanici VALUES (?,?,?,?)",
                        (ad.lower(), tuz, _ozet(parola, tuz), datetime.now(timezone.utc).isoformat()))
    except sqlite3.IntegrityError:
        raise KullaniciHatasi("Bu kullanıcı adı zaten alınmış.") from None
    finally:
        con.close()


def giris_yap(ad: str, parola: str, db_yolu: str = VARSAYILAN_DB) -> bool:
    """Parola doğruysa True. Art arda AZAMI_DENEME yanlıştan sonra ad bir süre kilitlenir (KullaniciHatasi)."""
    ad = ad.strip().lower()
    con = _baglan(db_yolu)
    try:
        sayi, kilit = con.execute("SELECT sayi, kilit FROM deneme WHERE ad=?", (ad,)).fetchone() or (0, 0.0)
        kalan = kilit - time.time()
        if kalan > 0:
            raise KullaniciHatasi(f"Çok fazla yanlış deneme. {int(kalan // 60) + 1} dakika sonra tekrar deneyin.")
        satir = con.execute("SELECT tuz, ozet FROM kullanici WHERE ad=?", (ad,)).fetchone()
        if satir is None:  # zamanlama farkı kullanıcı varlığını sızdırmasın
            _ozet(parola, b"\0" * 16)
            dogru = False
        else:
            dogru = hmac.compare_digest(_ozet(parola, satir[0]), satir[1])
        with con:
            if dogru:
                con.execute("DELETE FROM deneme WHERE ad=?", (ad,))
            else:  # olmayan adlar da sayılır; kilit, hesabın var olup olmadığını belli etmez
                sayi += 1
                doldu = sayi >= AZAMI_DENEME
                con.execute("INSERT OR REPLACE INTO deneme VALUES (?,?,?)",
                            (ad, 0 if doldu else sayi, time.time() + KILIT_SANIYE if doldu else 0.0))
        return dogru
    finally:
        con.close()


def parola_degistir(ad: str, eski: str, yeni: str, db_yolu: str = VARSAYILAN_DB) -> None:
    if not giris_yap(ad, eski, db_yolu):
        raise KullaniciHatasi("Mevcut parola hatalı.")
    _parola_denetle(yeni)
    tuz = secrets.token_bytes(16)
    con = _baglan(db_yolu)
    try:
        with con:
            con.execute("UPDATE kullanici SET tuz=?, ozet=? WHERE ad=?", (tuz, _ozet(yeni, tuz), ad.strip().lower()))
    finally:
        con.close()


def hesabi_sil(ad: str, parola: str, db_yolu: str = VARSAYILAN_DB) -> None:
    """Hesabı ve başvuru geçmişini kalıcı olarak siler."""
    if not giris_yap(ad, parola, db_yolu):
        raise KullaniciHatasi("Parola hatalı.")
    con = _baglan(db_yolu)
    try:
        with con:
            con.execute("DELETE FROM gecmis WHERE ad=?", (ad.strip().lower(),))
            con.execute("DELETE FROM kullanici WHERE ad=?", (ad.strip().lower(),))
    finally:
        con.close()


def gecmise_ekle(ad: str, risk: float, model_karari: str, nihai_karar: str, ozet: dict, db_yolu: str = VARSAYILAN_DB) -> None:
    con = _baglan(db_yolu)
    try:
        with con:
            con.execute("INSERT INTO gecmis (ad, zaman, risk, model_karari, nihai_karar, ozet) VALUES (?,?,?,?,?,?)",
                        (ad.lower(), datetime.now(timezone.utc).isoformat(timespec="seconds"), float(risk),
                         model_karari, nihai_karar, json.dumps(ozet, ensure_ascii=False)))
    finally:
        con.close()


def gecmis(ad: str, db_yolu: str = VARSAYILAN_DB, limit: int = 50) -> list[dict]:
    con = _baglan(db_yolu)
    try:
        satirlar = con.execute("SELECT zaman, risk, model_karari, nihai_karar, ozet FROM gecmis WHERE ad=? ORDER BY id DESC LIMIT ?",
                               (ad.lower(), limit)).fetchall()
    finally:
        con.close()
    return [{"zaman": z, "risk": r, "model_karari": m, "nihai_karar": n, **json.loads(o)} for z, r, m, n, o in satirlar]


def gecmisi_sil(ad: str, db_yolu: str = VARSAYILAN_DB) -> None:
    con = _baglan(db_yolu)
    try:
        with con:
            con.execute("DELETE FROM gecmis WHERE ad=?", (ad.lower(),))
    finally:
        con.close()
