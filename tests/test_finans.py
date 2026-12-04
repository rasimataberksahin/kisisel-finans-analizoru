"""Projenin testleri. Çalıştırmak için: python -m pytest"""

import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from finans.kategorilendirici import Kategorilendirici
from finans.modeller import Hesap, Islem
from finans.okuyucular import otomatik_oku, turkce_sayi
from finans.veri_uretici import banka_formatlarinda_yaz, dokum_uret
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

    

# --- okuyucular ---

@pytest.mark.parametrize("metin, beklenen", [
    ("1.234,56", 1234.56),
    ("-45.000,00 TL", -45000.0),
    ("152,60", 152.6),
    ("", 0.0),
    (12.5, 12.5),
])
def test_turkce_sayi(metin, beklenen):
    assert turkce_sayi(metin) == beklenen


def test_iki_banka_formati_ayni_sonucu_verir(tmp_path):
    orijinal = dokum_uret(ay_sayisi=2)
    banka_formatlarinda_yaz(orijinal, tmp_path)
    a = otomatik_oku(tmp_path / "format_a.csv")
    b = otomatik_oku(tmp_path / "format_b.csv")
    assert a.equals(orijinal)
    assert b.equals(orijinal)


def test_taninmayan_format_hata_verir(tmp_path):
    yol = tmp_path / "garip.csv"
    yol.write_text("x;y\n1;2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        otomatik_oku(yol)