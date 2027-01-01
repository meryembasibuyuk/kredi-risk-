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
EPOSTA_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
KOD_SANIYE = 10 * 60
KOD_ARALIK = 60          # aynı adrese iki kod arası en az süre
SAATLIK_ADRES = 5        # bir adrese saatte en çok
SAATLIK_TOPLAM = 40      # gönderici hesabı korumak için saatte en çok
KOD_HATASI = "Kod hatalı veya süresi dolmuş."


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
    if "eposta" not in [s[1] for s in con.execute("PRAGMA table_info(kullanici)")]:  # eski veritabanı
        con.execute("ALTER TABLE kullanici ADD COLUMN eposta TEXT")
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS eposta_tekil ON kullanici (eposta)")
    con.execute("CREATE TABLE IF NOT EXISTS bekleyen (eposta TEXT, tur TEXT, ad TEXT, tuz BLOB, ozet BLOB, "
                "kod_ozet BLOB NOT NULL, son REAL NOT NULL, deneme INTEGER NOT NULL, PRIMARY KEY (eposta, tur))")
    con.execute("CREATE TABLE IF NOT EXISTS gonderim (eposta TEXT NOT NULL, zaman REAL NOT NULL)")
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
            con.execute("INSERT INTO kullanici (ad, tuz, ozet, olusturma) VALUES (?,?,?,?)",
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
            con.execute("DELETE FROM gonderim WHERE eposta IN (SELECT eposta FROM kullanici WHERE ad=?)", (ad.strip().lower(),))
            con.execute("DELETE FROM bekleyen WHERE eposta IN (SELECT eposta FROM kullanici WHERE ad=?)", (ad.strip().lower(),))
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


# ------------------------------------------------------------------ E-posta doğrulama
def _eposta_denetle(eposta: str) -> str:
    eposta = eposta.strip().lower()
    if len(eposta) > 254 or not EPOSTA_RE.match(eposta):
        raise KullaniciHatasi("Geçerli bir e-posta adresi yazın.")
    return eposta


def _sinir_denetle(con: sqlite3.Connection, eposta: str) -> None:
    simdi = time.time()
    con.execute("DELETE FROM gonderim WHERE zaman < ?", (simdi - 3600,))
    sayi, son = con.execute("SELECT COUNT(*), MAX(zaman) FROM gonderim WHERE eposta=?", (eposta,)).fetchone()
    if son and simdi - son < KOD_ARALIK:
        raise KullaniciHatasi("Yeni kod istemek için bir dakika bekleyin.")
    if sayi >= SAATLIK_ADRES or con.execute("SELECT COUNT(*) FROM gonderim").fetchone()[0] >= SAATLIK_TOPLAM:
        raise KullaniciHatasi("Çok fazla kod istendi. Bir saat sonra tekrar deneyin.")


def _kod_yolla(con, eposta: str, tur: str, ad, tuz, ozet, gonder) -> None:
    """Kodu üretir, yalnızca özetini saklar ve gonder(eposta, kod) ile yollar."""
    kod = f"{secrets.randbelow(1_000_000):06d}"
    with con:
        con.execute("INSERT INTO gonderim VALUES (?,?)", (eposta, time.time()))
        if gonder is None:  # kayıtlı olmayan adres: dışarıdan aynı görünsün
            return
        con.execute("INSERT OR REPLACE INTO bekleyen VALUES (?,?,?,?,?,?,?,0)",
                    (eposta, tur, ad, tuz, ozet, hashlib.sha256(kod.encode()).digest(), time.time() + KOD_SANIYE))
    try:
        gonder(eposta, kod)
    except Exception:
        with con:
            con.execute("DELETE FROM bekleyen WHERE eposta=? AND tur=?", (eposta, tur))
        raise


def kayit_kodu_iste(ad: str, parola: str, eposta: str, gonder, db_yolu: str = VARSAYILAN_DB) -> str:
    """Bilgiler uygunsa e-postaya kod yollar. Hesap, kod doğrulanmadan açılmaz."""
    ad = ad.strip().lower()
    if not KULLANICI_RE.match(ad):
        raise KullaniciHatasi("Kullanıcı adı 3-32 karakter olmalı (harf, rakam, _ . -).")
    _parola_denetle(parola)
    eposta = _eposta_denetle(eposta)
    con = _baglan(db_yolu)
    try:
        if con.execute("SELECT 1 FROM kullanici WHERE ad=?", (ad,)).fetchone():
            raise KullaniciHatasi("Bu kullanıcı adı zaten alınmış.")
        if con.execute("SELECT 1 FROM kullanici WHERE eposta=?", (eposta,)).fetchone():
            raise KullaniciHatasi("Bu e-posta ile zaten bir hesap var.")
        _sinir_denetle(con, eposta)
        tuz = secrets.token_bytes(16)
        _kod_yolla(con, eposta, "kayit", ad, tuz, _ozet(parola, tuz), gonder)
    finally:
        con.close()
    return eposta


def sifirlama_kodu_iste(eposta: str, gonder, db_yolu: str = VARSAYILAN_DB) -> str:
    """Adres kayıtlıysa parola sıfırlama kodu yollar; kayıtlı olup olmadığını belli etmez."""
    eposta = _eposta_denetle(eposta)
    con = _baglan(db_yolu)
    try:
        _sinir_denetle(con, eposta)
        satir = con.execute("SELECT ad FROM kullanici WHERE eposta=?", (eposta,)).fetchone()
        _kod_yolla(con, eposta, "sifirla", satir[0] if satir else None, None, None, gonder if satir else None)
    finally:
        con.close()
    return eposta


def _kod_denetle(con, eposta: str, tur: str, kod: str):
    satir = con.execute("SELECT ad, tuz, ozet, kod_ozet, son, deneme FROM bekleyen WHERE eposta=? AND tur=?",
                        (eposta, tur)).fetchone()
    if satir is None or time.time() > satir[4] or satir[5] >= AZAMI_DENEME:
        raise KullaniciHatasi(KOD_HATASI)
    if not hmac.compare_digest(hashlib.sha256(kod.strip().encode()).digest(), satir[3]):
        with con:
            con.execute("UPDATE bekleyen SET deneme=deneme+1 WHERE eposta=? AND tur=?", (eposta, tur))
        raise KullaniciHatasi(KOD_HATASI)
    return satir[:3]


def kaydi_dogrula(eposta: str, kod: str, db_yolu: str = VARSAYILAN_DB) -> str:
    """Kod doğruysa hesabı açar ve kullanıcı adını döndürür."""
    eposta = eposta.strip().lower()
    con = _baglan(db_yolu)
    try:
        ad, tuz, ozet = _kod_denetle(con, eposta, "kayit", kod)
        try:
            with con:
                con.execute("INSERT INTO kullanici (ad, tuz, ozet, olusturma, eposta) VALUES (?,?,?,?,?)",
                            (ad, tuz, ozet, datetime.now(timezone.utc).isoformat(), eposta))
                con.execute("DELETE FROM bekleyen WHERE eposta=? AND tur='kayit'", (eposta,))
        except sqlite3.IntegrityError:
            raise KullaniciHatasi("Bu kullanıcı adı veya e-posta artık alınmış.") from None
    finally:
        con.close()
    return ad


def parola_sifirla(eposta: str, kod: str, yeni: str, db_yolu: str = VARSAYILAN_DB) -> str:
    eposta = eposta.strip().lower()
    _parola_denetle(yeni)
    con = _baglan(db_yolu)
    try:
        ad = _kod_denetle(con, eposta, "sifirla", kod)[0]
        tuz = secrets.token_bytes(16)
        with con:
            con.execute("UPDATE kullanici SET tuz=?, ozet=? WHERE ad=?", (tuz, _ozet(yeni, tuz), ad))
            con.execute("DELETE FROM bekleyen WHERE eposta=? AND tur='sifirla'", (eposta,))
            con.execute("DELETE FROM deneme WHERE ad=?", (ad,))
    finally:
        con.close()
    return ad
