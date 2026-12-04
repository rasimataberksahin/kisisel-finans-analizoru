"""İşlemleri açıklamalarına göre kategorize eder."""

from abc import ABC, abstractmethod
from collections import Counter


class Kural(ABC):
    """Bütün kuralların uyması gereken sözleşme."""

    def __init__(self, kategori):
        self.kategori = kategori

    @abstractmethod
    def eslesir_mi(self, islem):
        """İşlem bu kurala uyuyorsa True döndürmeli."""


class GelirKurali(Kural):
    """Artı tutarlı her işlem gelirdir."""

    def __init__(self):
        super().__init__("Gelir")

    def eslesir_mi(self, islem):
        return not islem.harcama_mi


class AnahtarKelimeKurali(Kural):
    """Açıklamada kelimelerden biri geçiyorsa eşleşir."""

    def __init__(self, kategori, kelimeler):
        super().__init__(kategori)
        self.kelimeler = [k.upper() for k in kelimeler]

    def eslesir_mi(self, islem):
        return any(k in islem.aciklama for k in self.kelimeler)

    def __repr__(self):
        return f"AnahtarKelimeKurali({self.kategori!r}, {self.kelimeler})"


class Kategorilendirici:
    """Kuralları sırayla dener; ilk eşleşen kazanır."""

    def __init__(self, kurallar):
        self.kurallar = list(kurallar)

    def kategori_bul(self, islem):
        for kural in self.kurallar:
            if kural.eslesir_mi(islem):      # polymorphism
                return kural.kategori
        return "Diğer"

    def uygula(self, hesap):
        """Hesaptaki her işleme kategori yazar, kategori sayılarını döndürür."""
        for islem in hesap:
            islem.kategori = self.kategori_bul(islem)
        return Counter(islem.kategori for islem in hesap)

    @classmethod
    def varsayilan(cls):
        return cls([
            GelirKurali(),
            AnahtarKelimeKurali("Kira", ["KIRA"]),
            AnahtarKelimeKurali("Fatura", ["TURKCELL", "ENERJISA", "IGDAS"]),
            AnahtarKelimeKurali("Abonelik", ["NETFLIX", "SPOTIFY"]),
            AnahtarKelimeKurali("Market", ["MIGROS", "A101", "BIM", "CARREFOUR"]),
            AnahtarKelimeKurali("Restoran", ["YEMEKSEPETI", "BURGER", "STARBUCKS"]),
            AnahtarKelimeKurali("Ulaşım", ["ISTANBULKART", "UBER", "SHELL", "OPET"]),
            AnahtarKelimeKurali("Eğlence", ["STEAM", "BILETIX", "CINEVIP"]),
            AnahtarKelimeKurali("Giyim", ["ZARA", "WAIKIKI", "TRENDYOL"]),
        ])