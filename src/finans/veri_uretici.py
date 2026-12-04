"""NumPy ile gerçekçi, sahte bir banka dökümü üretir."""

import numpy as np
import pandas as pd

# Her ay sabit günde gelen ödemeler: (gün, açıklama, ortalama tutar)
SABIT_GIDERLER = [
    (5, "KIRA ODEMESI", 15000),
    (10, "TURKCELL FATURA", 450),
    (12, "ENERJISA ELEKTRIK", 700),
    (15, "IGDAS DOGALGAZ", 600),
    (20, "NETFLIX", 230),
    (20, "SPOTIFY", 100),
]

# Ay içinde rastgele günlerde olan harcamalar:
# kategori: (işyerleri, ortalama tutar, aylık ortalama adet)
DEGISKEN_HARCAMALAR = {
    "market": (["MIGROS", "A101", "BIM", "CARREFOURSA"], 450, 10),
    "restoran": (["YEMEKSEPETI", "BURGER KING", "STARBUCKS"], 320, 6),
    "ulasim": (["ISTANBULKART", "UBER", "SHELL", "OPET"], 250, 8),
    "eglence": (["STEAM", "BILETIX", "PARIBU CINEVIP"], 400, 2),
    "giyim": (["ZARA", "LC WAIKIKI", "TRENDYOL"], 900, 1.5),
}

KIS_AYLARI = (12, 1, 2)


def _ay_uret(rng, ay_basi):
    """Tek bir ayın işlemlerini (tarih, açıklama, tutar) listesi olarak döndürür."""
    satirlar = [(ay_basi, "MAAS ODEMESI", 45000)]

    for gun, aciklama, ortalama in SABIT_GIDERLER:
        tutar = ortalama * rng.normal(1, 0.1)          # ±%10 oynasın
        if "DOGALGAZ" in aciklama and ay_basi.month in KIS_AYLARI:
            tutar *= 3                                 # kışın doğalgaz 3 kat
        tarih = ay_basi + pd.Timedelta(days=gun - 1)
        satirlar.append((tarih, aciklama, -tutar))

    for yerler, ortalama, adet in DEGISKEN_HARCAMALAR.values():
        n = rng.poisson(adet)                          # bu ay kaç kez?
        gunler = rng.integers(0, ay_basi.days_in_month, size=n)
        tutarlar = rng.gamma(2, ortalama / 2, size=n)  # hep pozitif, sağa çarpık
        secilenler = rng.choice(yerler, size=n)
        for gun, yer, tutar in zip(gunler, secilenler, tutarlar):
            tarih = ay_basi + pd.Timedelta(days=int(gun))
            aciklama = f"POS {yer} {rng.integers(1000, 9999)}"
            satirlar.append((tarih, aciklama, -tutar))

    return satirlar


def dokum_uret(baslangic="2025-12-01", ay_sayisi=12, seed=42):
    """ay_sayisi aylık sahte dökümü DataFrame olarak döndürür."""
    rng = np.random.default_rng(seed)
    aylar = pd.date_range(baslangic, periods=ay_sayisi, freq="MS")

    satirlar = []
    for ay in aylar:
        satirlar.extend(_ay_uret(rng, ay))

    df = pd.DataFrame(satirlar, columns=["tarih", "aciklama", "tutar"])
    df["tutar"] = df["tutar"].round(2)
    return df.sort_values("tarih", kind="stable", ignore_index=True)

    

def _turkce_yaz(sayi):
    """45000.5 → '45.000,50'"""
    return f"{sayi:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def banka_formatlarinda_yaz(df, klasor):
    """Standart dökümü iki farklı banka formatında CSV olarak kaydeder (okuyucuları denemek için)."""
    klasor.mkdir(parents=True, exist_ok=True)

    format_a = pd.DataFrame({
        "İşlem Tarihi": df["tarih"].dt.strftime("%d.%m.%Y"),
        "Açıklama": df["aciklama"],
        "Tutar": df["tutar"].map(_turkce_yaz),
    })
    format_a.to_csv(klasor / "format_a.csv", sep=";", index=False, encoding="utf-8-sig")

    format_b = pd.DataFrame({
        "Tarih": df["tarih"].dt.strftime("%d/%m/%Y"),
        "Açıklama": df["aciklama"],
        "Borç": df["tutar"].where(df["tutar"] < 0).abs().map(_turkce_yaz, na_action="ignore"),
        "Alacak": df["tutar"].where(df["tutar"] > 0).map(_turkce_yaz, na_action="ignore"),
    })
    format_b.to_csv(klasor / "format_b.csv", sep=";", index=False, encoding="cp1254")