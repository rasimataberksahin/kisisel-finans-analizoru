"""Farklı banka dökümü formatlarını tek bir standart tabloya çevirir.

Standart tablo: tarih (datetime), aciklama (str), tutar (float, eksi = harcama)
"""

from abc import ABC, abstractmethod

import pandas as pd

STANDART_SUTUNLAR = ["tarih", "aciklama", "tutar"]


def turkce_sayi(deger):
    """'1.234,56' / '-45.000,00 TL' gibi Türkçe yazılmış sayıyı float'a çevirir."""
    if isinstance(deger, (int, float)):
        return float(deger)
    metin = str(deger).replace("TL", "").replace(" ", "").strip()
    if metin == "":
        return 0.0
    metin = metin.replace(".", "").replace(",", ".")   # binlik noktayı at, virgülü noktaya çevir
    return float(metin)


def csv_oku(yol):
    """Önce UTF-8, olmazsa Türkçe Windows kodlamasıyla (cp1254) okur."""
    for kodlama in ("utf-8-sig", "cp1254"):
        try:
            return pd.read_csv(yol, sep=";", dtype=str, encoding=kodlama)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"{yol} dosyasının kodlaması okunamadı")


class DokumOkuyucu(ABC):
    """Bütün format okuyucularının sözleşmesi."""

    GEREKLI_SUTUNLAR = ()

    @classmethod
    def uygun_mu(cls, sutunlar):
        """Dosyanın başlıkları bu formata uyuyor mu?"""
        return set(cls.GEREKLI_SUTUNLAR) <= set(sutunlar)

    @abstractmethod
    def _standartlastir(self, ham):
        """Ham tabloyu tarih, aciklama, tutar sütunlarına çevirmeli."""

    def oku(self, yol):
        ham = csv_oku(yol)
        df = self._standartlastir(ham)
        df = df[STANDART_SUTUNLAR].dropna()
        df = df[df["tutar"] != 0]
        return df.sort_values("tarih", kind="stable", ignore_index=True)


class TekTutarOkuyucu(DokumOkuyucu):
    """Format A: tek 'Tutar' sütunu (eksi = harcama), tarih 'GG.AA.YYYY'."""

    GEREKLI_SUTUNLAR = ("İşlem Tarihi", "Açıklama", "Tutar")

    def _standartlastir(self, ham):
        return pd.DataFrame({
            "tarih": pd.to_datetime(ham["İşlem Tarihi"], format="%d.%m.%Y"),
            "aciklama": ham["Açıklama"].str.strip(),
            "tutar": ham["Tutar"].map(turkce_sayi),
        })


class BorcAlacakOkuyucu(DokumOkuyucu):
    """Format B: ayrı 'Borç' ve 'Alacak' sütunları, tarih 'GG/AA/YYYY'."""

    GEREKLI_SUTUNLAR = ("Tarih", "Açıklama", "Borç", "Alacak")

    def _standartlastir(self, ham):
        borc = ham["Borç"].fillna("").map(turkce_sayi)
        alacak = ham["Alacak"].fillna("").map(turkce_sayi)
        return pd.DataFrame({
            "tarih": pd.to_datetime(ham["Tarih"], format="%d/%m/%Y"),
            "aciklama": ham["Açıklama"].str.strip(),
            "tutar": alacak - borc,
        })


OKUYUCULAR = [TekTutarOkuyucu, BorcAlacakOkuyucu]


def otomatik_oku(yol):
    """Dosyanın başlıklarına bakıp doğru okuyucuyu seçer (factory)."""
    sutunlar = csv_oku(yol).columns
    for okuyucu_sinifi in OKUYUCULAR:
        if okuyucu_sinifi.uygun_mu(sutunlar):
            return okuyucu_sinifi().oku(yol)
    raise ValueError(f"Tanınmayan döküm formatı. Sütunlar: {list(sutunlar)}")