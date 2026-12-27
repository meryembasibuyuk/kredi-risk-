"""Yüzde sayılarına doğru Türkçe ek: %6'sını, %91'ine, %50'sinin."""
_BIRLER = {1: "i", 2: "si", 3: "ü", 4: "ü", 5: "i", 6: "sı", 7: "si", 8: "i", 9: "u"}
_ONLAR = {0: "ı", 10: "u", 20: "si", 30: "u", 40: "ı", 50: "si", 60: "ı", 70: "i", 80: "i", 90: "ı"}


def yuzde(sayi: float, hal: str = "belirtme") -> str:
    """hal: 'belirtme' (%20'sini), 'yonelme' (%20'sine) ya da 'tamlayan' (%20'sinin)."""
    n = int(f"{sayi:.0f}")
    if n % 10:
        ek = _BIRLER[n % 10]
    elif n and n % 100 == 0:
        ek = "ü"  # yüz
    else:
        ek = _ONLAR[n % 100]
    unlu = ek[-1]
    if hal == "yonelme":  # %5'ine, %6'sına
        ek = ek + "n" + ("a" if unlu in "ıu" else "e")
    elif hal == "tamlayan":  # %5'inin, %6'sının
        ek = ek + "n" + unlu + "n"
    else:  # %5'ini, %6'sını
        ek = ek + "n" + unlu
    return f"%{n}'{ek}"
