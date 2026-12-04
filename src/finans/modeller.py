"""Projenin veri modelleri: Islem ve Hesap."""

from dataclasses import dataclass
from datetime import date

import pandas as pd


@dataclass
class Islem:
    """Banka dökümündeki tek bir satır."""

    tarih: date
    aciklama: str
    tutar: float              # eksi = harcama, artı = gelir
    kategori: str = "Diğer"

    def __post_init__(self):
        # dataclass, __init__'ten hemen sonra bunu çalıştırır
        self.aciklama = self.aciklama.strip().upper()
        if self.tutar == 0:
            raise ValueError("Tutar 0 olamaz")

    @property
    def harcama_mi(self):
        return self.tutar < 0


class Hesap:
    """Bir banka hesabı ve işlemleri (composition: Hesap, İşlemlere SAHİPTİR)."""

    def __init__(self, ad):
        self.ad = ad
        self.islemler = []     # her hesaba kendi listesi

    @classmethod
    def dataframe_den(cls, ad, df):
        """tarih, aciklama, tutar sütunlu bir DataFrame'den Hesap kurar."""
        hesap = cls(ad)
        tarihler = pd.to_datetime(df["tarih"]).dt.date
        for tarih, aciklama, tutar in zip(tarihler, df["aciklama"], df["tutar"]):
            hesap.ekle(Islem(tarih, aciklama, float(tutar)))
        return hesap
    
    def ekle(self, islem):
        if not isinstance(islem, Islem):
            raise TypeError("Sadece Islem nesnesi eklenebilir")
        self.islemler.append(islem)

    @property
    def bakiye(self):
        return sum(i.tutar for i in self.islemler)

    @property
    def toplam_gider(self):
        return sum(i.tutar for i in self.islemler if i.harcama_mi)

    @property
    def toplam_gelir(self):
        return sum(i.tutar for i in self.islemler if not i.harcama_mi)

    def to_dataframe(self):
        return pd.DataFrame([vars(i) for i in self.islemler])

    def __len__(self):
        return len(self.islemler)

    def __iter__(self):
        return iter(self.islemler)

    def __repr__(self):
        return f"Hesap({self.ad!r}, {len(self)} işlem, bakiye={self.bakiye:,.2f} TL)"