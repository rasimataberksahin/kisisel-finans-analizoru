"""Döküm üzerinden otomatik içgörüler: anormal harcamalar, düzenli ödemeler, tahmin."""

import numpy as np
import pandas as pd


def _giderler(islemler):
    """Sadece harcamaları alır; tutarı pozitife çevirir, tarihi datetime yapar."""
    df = islemler[islemler["tutar"] < 0].copy()
    df["tutar"] = -df["tutar"]
    df["tarih"] = pd.to_datetime(df["tarih"])
    return df


def anormal_harcamalar(islemler, katsayi=1.5, en_az_islem=8):
    """Her kategoride IQR yöntemine göre sıra dışı büyük harcamaları bulur.

    Sınır = Q3 + katsayi × (Q3 − Q1). Sınırın üstündeki harcamalar anormaldir.
    """
    df = _giderler(islemler)
    gruplar = df.groupby("kategori")["tutar"]

    q1 = gruplar.transform("quantile", 0.25)
    q3 = gruplar.transform("quantile", 0.75)
    df["sinir"] = q3 + katsayi * (q3 - q1)
    df["kat"] = df["tutar"] / gruplar.transform("median")   # medyanın kaç katı?

    yeterli = gruplar.transform("size") >= en_az_islem         # az veriyle karar verme
    anormal = df[yeterli & (df["tutar"] > df["sinir"])]

    sutunlar = ["tarih", "aciklama", "kategori", "tutar", "sinir", "kat"]
    sonuc = anormal[sutunlar].sort_values("kat", ascending=False, ignore_index=True)
    return sonuc.round({"tutar": 2, "sinir": 2, "kat": 2})


def duzenli_odemeler(islemler, en_az_ay=3, gun_sapmasi=3, tutar_degiskenligi=0.25):
    """Her ay yaklaşık aynı gün ve tutarda tekrar eden ödemeleri bulur (kira, fatura, abonelik)."""
    df = _giderler(islemler)
    df["isyeri"] = df["aciklama"].str.replace(r"\d+", "", regex=True).str.strip()
    df["ay"] = df["tarih"].dt.to_period("M")

    ozet = df.groupby("isyeri").agg(
        islem_sayisi=("tutar", "size"),
        ay_sayisi=("ay", "nunique"),
        ortalama_tutar=("tutar", "mean"),
        tutar_std=("tutar", "std"),
        gun=("tarih", lambda t: t.dt.day.median()),
        gun_std=("tarih", lambda t: t.dt.day.std()),
    )

    duzenli = ozet[
        (ozet["ay_sayisi"] >= en_az_ay)
        & (ozet["islem_sayisi"] == ozet["ay_sayisi"])          # ayda en fazla bir kez
        & (ozet["gun_std"] <= gun_sapmasi)                     # hep aynı günlerde
        & (ozet["tutar_std"] / ozet["ortalama_tutar"] <= tutar_degiskenligi)  # tutar sabite yakın
    ].copy()

    duzenli["yillik_maliyet"] = duzenli["ortalama_tutar"] * 12
    sutunlar = ["ay_sayisi", "gun", "ortalama_tutar", "yillik_maliyet"]
    return duzenli[sutunlar].sort_values("yillik_maliyet", ascending=False).round(2)


def gider_tahmini(aylik, pencere=3):
    """Gelecek ayın giderini iki yöntemle tahmin eder.

    aylik: ay, gider sütunlu DataFrame (Veritabani.aylik_ozet).
    """
    y = aylik["gider"].to_numpy()
    x = np.arange(len(y))

    egim, kesisim = np.polyfit(x, y, deg=1)           # en küçük kareler doğrusu
    trend = egim * len(y) + kesisim                   # bir sonraki x için

    return {
        "trend_tahmini": round(float(trend), 2),
        "aylik_egim": round(float(egim), 2),
        "hareketli_ortalama": round(float(y[-pencere:].mean()), 2),
    }