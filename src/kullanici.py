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
from datetime import datetime, timezone

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
VARSAYILAN_DB = os.path.join(KOK, "data", "kullanicilar.db")
TUR_SAYISI = 200_000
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
    return con


def _ozet(parola: str, tuz: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", parola.encode("utf-8"), tuz, TUR_SAYISI)


def kayit_ol(ad: str, parola: str, db_yolu: str = VARSAYILAN_DB) -> None:
    ad = ad.strip()
    if not KULLANICI_RE.match(ad):
        raise KullaniciHatasi("Kullanıcı adı 3-32 karakter olmalı (harf, rakam, _ . -).")
    if len(parola) < 8:
        raise KullaniciHatasi("Parola en az 8 karakter olmalı.")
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
    con = _baglan(db_yolu)
    try:
        satir = con.execute("SELECT tuz, ozet FROM kullanici WHERE ad=?", (ad.strip().lower(),)).fetchone()
    finally:
        con.close()
    if satir is None:  # zamanlama farkı kullanıcı varlığını sızdırmasın
        _ozet(parola, b"\0" * 16)
        return False
    return hmac.compare_digest(_ozet(parola, satir[0]), satir[1])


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
