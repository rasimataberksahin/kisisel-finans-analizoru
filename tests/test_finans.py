"""Projenin testleri. Çalıştırmak için: python -m pytest"""

import sys
from datetime import date
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(KOK))

import pandas as pd

from finans import icgoruler
from finans.kategorilendirici import Kategorilendirici
from finans.modeller import Hesap, Islem
from finans.okuyucular import otomatik_oku, turkce_sayi
from finans.rapor import html_rapor_yaz
from finans.veri_uretici import banka_formatlarinda_yaz, dokum_uret
from finans.veritabani import Veritabani
from main import argumanlari_oku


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


# --- içgörüler ---

def test_anormal_harcama_bulunur():
    tutarlar = [-100, -110, -95, -105, -100, -98, -102, -107, -1000]
    islemler = pd.DataFrame({
        "tarih": pd.date_range("2026-01-01", periods=len(tutarlar)),
        "aciklama": "POS MIGROS",
        "tutar": tutarlar,
        "kategori": "Market",
    })
    sonuc = icgoruler.anormal_harcamalar(islemler)
    assert list(sonuc["tutar"]) == [1000]


def test_az_islemli_kategoride_anormal_aranmaz():
    islemler = pd.DataFrame({
        "tarih": pd.date_range("2026-01-01", periods=3),
        "aciklama": "POS ZARA",
        "tutar": [-100, -100, -5000],
        "kategori": "Giyim",
    })
    assert icgoruler.anormal_harcamalar(islemler).empty


def test_duzenli_odeme_bulunur_rastgele_harcama_bulunmaz():
    netflix = pd.DataFrame({
        "tarih": pd.to_datetime(["2026-01-20", "2026-02-20", "2026-03-20", "2026-04-20"]),
        "aciklama": "NETFLIX",
        "tutar": [-230, -230, -235, -230],
    })
    market = pd.DataFrame({
        "tarih": pd.to_datetime(["2026-01-03", "2026-02-17", "2026-03-09", "2026-04-28"]),
        "aciklama": ["POS MIGROS 1", "POS MIGROS 2", "POS MIGROS 3", "POS MIGROS 4"],
        "tutar": [-120, -900, -60, -450],
    })
    islemler = pd.concat([netflix, market], ignore_index=True)
    sonuc = icgoruler.duzenli_odemeler(islemler)
    assert list(sonuc.index) == ["NETFLIX"]


def test_dogrusal_trend_tahmini():
    aylik = pd.DataFrame({"gider": [100.0, 110.0, 120.0, 130.0]})   # her ay +10
    tahmin = icgoruler.gider_tahmini(aylik, pencere=2)
    assert tahmin["trend_tahmini"] == 140.0
    assert tahmin["aylik_egim"] == 10.0
    assert tahmin["hareketli_ortalama"] == 125.0


# --- bütçe ---

def test_butce_tekrar_belirlenince_guncellenir(tmp_path):
    with Veritabani(tmp_path / "test.db") as db:
        db.butce_belirle({"Market": 1000})
        db.butce_belirle({"Market": 1500})
        tablo = db.sorgu("SELECT * FROM butceler")
    assert len(tablo) == 1
    assert tablo["aylik_limit"][0] == 1500


def test_butce_raporu_durumlari(tmp_path):
    h = Hesap("Test")
    h.ekle(Islem(date(2026, 1, 2), "POS MIGROS", -1200))   # limit 1000 → AŞILDI
    h.ekle(Islem(date(2026, 1, 3), "POS UBER", -90))       # limit 100 → YAKIN
    h.ekle(Islem(date(2026, 1, 4), "POS ZARA", -50))       # bütçesi yok → raporda yok
    Kategorilendirici.varsayilan().uygula(h)

    with Veritabani(tmp_path / "test.db") as db:
        db.hesap_kaydet(h)
        db.butce_belirle({"Market": 1000, "Ulaşım": 100})
        rapor = db.butce_raporu("Test")

    durumlar = dict(zip(rapor["kategori"], rapor["durum"]))
    assert durumlar == {"Market": "AŞILDI", "Ulaşım": "YAKIN"}


def test_negatif_butce_reddedilir(tmp_path):
    import sqlite3
    with pytest.raises(sqlite3.IntegrityError):
        with Veritabani(tmp_path / "test.db") as db:
            db.butce_belirle({"Market": -5})


# --- komut satırı ve rapor ---

def test_varsayilan_argumanlar():
    args = argumanlari_oku([])
    assert args.seed == 42
    assert args.ay_sayisi == 12
    assert args.ayrintili is False


def test_argumanlar_degistirilebilir(tmp_path):
    args = argumanlari_oku(["--seed", "7", "--ay-sayisi", "24", "--cikti", str(tmp_path), "-v"])
    assert (args.seed, args.ay_sayisi, args.cikti, args.ayrintili) == (7, 24, tmp_path, True)


def test_html_rapor_tek_dosya_olusur(tmp_path):
    resim = tmp_path / "grafik.png"
    resim.write_bytes(b"\x89PNG sahte")
    tablo = pd.DataFrame({"kategori": ["Market"], "toplam": [1234.5]})

    yol = html_rapor_yaz(tmp_path / "rapor.html", {"İşlem sayısı": 3},
                         {"Kategoriler": tablo}, [resim])
    icerik = yol.read_text(encoding="utf-8")
    assert "Market" in icerik
    assert "1,234.50" in icerik
    assert "data:image/png;base64," in icerik      # resim dosyanın içine gömülü