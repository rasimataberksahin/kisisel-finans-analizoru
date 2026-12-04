"""Projenin testleri. Çalıştırmak için: python -m pytest"""

import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from finans.kategorilendirici import Kategorilendirici
from finans.modeller import Hesap, Islem
from finans.veri_uretici import dokum_uret
from finans.veritabani import Veritabani


def ornek_hesap():
    h = Hesap("Test")
    h.ekle(Islem(date(2026, 1, 1), "MAAS", 1000))
    h.ekle(Islem(date(2026, 1, 2), "POS MIGROS 1234", -200))
    h.ekle(Islem(date(2026, 1, 3), "POS UBER 5678", -50))
    return h


# --- modeller ---

def test_islem_aciklamayi_temizler():
    islem = Islem(date(2026, 1, 1), "  migros ", -10)
    assert islem.aciklama == "MIGROS"


def test_sifir_tutar_hata_verir():
    with pytest.raises(ValueError):
        Islem(date(2026, 1, 1), "X", 0)


def test_hesap_toplamlari():
    h = ornek_hesap()
    assert h.toplam_gelir == 1000
    assert h.toplam_gider == -250
    assert h.bakiye == 750
    assert len(h) == 3


def test_hesaba_sadece_islem_eklenir():
    with pytest.raises(TypeError):
        Hesap("Test").ekle("MIGROS")


# --- kategorilendirici ---

def test_kategoriler_dogru_atanir():
    h = ornek_hesap()
    Kategorilendirici.varsayilan().uygula(h)
    assert [i.kategori for i in h] == ["Gelir", "Market", "Ulaşım"]


def test_arti_tutar_her_zaman_gelirdir():
    iade = Islem(date(2026, 1, 5), "POS MIGROS IADE", 80)
    assert Kategorilendirici.varsayilan().kategori_bul(iade) == "Gelir"


def test_eslesmeyen_islem_diger_olur():
    islem = Islem(date(2026, 1, 5), "BILINMEYEN DUKKAN", -30)
    assert Kategorilendirici.varsayilan().kategori_bul(islem) == "Diğer"


# --- veri üretici ve veritabanı ---

def test_ayni_seed_ayni_veriyi_uretir():
    assert dokum_uret(seed=1).equals(dokum_uret(seed=1))


def test_iki_kez_kaydetmek_veriyi_ikiye_katlamaz(tmp_path):
    h = ornek_hesap()
    with Veritabani(tmp_path / "test.db") as db:
        db.hesap_kaydet(h)
        db.hesap_kaydet(h)
        adet = db.sorgu("SELECT COUNT(*) AS n FROM islemler")["n"][0]
    assert adet == len(h)