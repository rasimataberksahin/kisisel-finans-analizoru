"""Projenin giriş noktası: döküm oku/üret → kategorize et → veritabanına yaz → grafik çiz."""

import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK / "src"))

import matplotlib
import pandas as pd

matplotlib.use("Agg")    # pencere açmadan, sadece dosyaya çiz

from finans import analiz, icgoruler
from finans.kategorilendirici import Kategorilendirici
from finans.modeller import Hesap
from finans.okuyucular import otomatik_oku
from finans.veri_uretici import banka_formatlarinda_yaz, dokum_uret
from finans.veritabani import Veritabani

VERI = KOK / "data"
CIKTI = KOK / "ciktilar"
HESAP_ADI = "Ziraat"


def veri_yukle():
    """data/gercek içinde CSV varsa onları okur, yoksa örnek döküm üretir."""
    gercek_dosyalar = sorted((VERI / "gercek").glob("*.csv"))
    if gercek_dosyalar:
        print(f"1/4 Gerçek döküm okunuyor ({len(gercek_dosyalar)} dosya)...")
        parcalar = [otomatik_oku(yol) for yol in gercek_dosyalar]
        df = pd.concat(parcalar, ignore_index=True).drop_duplicates()
        return df.sort_values("tarih", kind="stable", ignore_index=True)

    print("1/4 Örnek döküm üretiliyor...")
    df = dokum_uret()
    df.to_csv(VERI / "ornek_dokum.csv", index=False)
    banka_formatlarinda_yaz(df, VERI / "ornekler")
    return df


def main():
    VERI.mkdir(exist_ok=True)
    CIKTI.mkdir(exist_ok=True)

    df = veri_yukle()

    print("2/4 İşlemler kategorize ediliyor...")
    hesap = Hesap.dataframe_den(HESAP_ADI, df)
    sayilar = Kategorilendirici.varsayilan().uygula(hesap)

    print("3/4 Veritabanına yazılıyor...")
    with Veritabani(VERI / "finans.db") as db:
        db.hesap_kaydet(hesap)
        aylik = db.aylik_ozet(HESAP_ADI)
        kategori = db.kategori_ozet(HESAP_ADI)

    print("4/4 Grafikler çiziliyor...")
    grafikler = {
        "aylik_gider.png": analiz.aylik_gider_grafigi(aylik),
        "kategoriler.png": analiz.kategori_grafigi(kategori),
        "isi_haritasi.png": analiz.isi_haritasi(hesap.to_dataframe()),
    }
    for dosya_adi, fig in grafikler.items():
        fig.savefig(CIKTI / dosya_adi, dpi=150)

    en_buyuk = kategori.iloc[0]
    print()
    print(hesap)
    print(f"Kategorisiz işlem: {sayilar.get('Diğer', 0)}")
    print(f"En çok harcanan kategori: {en_buyuk['kategori']} ({en_buyuk['toplam']:,.0f} TL)")
    print(f"Aylık ortalama gider: {aylik['gider'].mean():,.0f} TL")
    print(f"Aylık ortalama birikim: {aylik['net'].mean():,.0f} TL")
    print(f"Grafikler: {CIKTI}")

    icgoru_raporu(hesap.to_dataframe(), aylik)


def icgoru_raporu(islemler, aylik):
    """Anormal harcamaları, düzenli ödemeleri ve tahmini yazdırır, CSV'ye kaydeder."""
    anormal = icgoruler.anormal_harcamalar(islemler)
    duzenli = icgoruler.duzenli_odemeler(islemler)
    tahmin = icgoruler.gider_tahmini(aylik)

    anormal.to_csv(CIKTI / "anormal_harcamalar.csv", index=False)
    duzenli.to_csv(CIKTI / "duzenli_odemeler.csv")

    print()
    print(f"=== Anormal harcamalar: {len(anormal)} adet (ilk 5) ===")
    print(anormal.head(5).to_string(index=False))

    print()
    print(f"=== Düzenli ödemeler: {len(duzenli)} adet ===")
    print(duzenli.to_string())
    print(f"Yıllık toplam: {duzenli['yillik_maliyet'].sum():,.0f} TL")

    print()
    print("=== Gelecek ay gider tahmini ===")
    print(f"Trend (doğrusal): {tahmin['trend_tahmini']:,.0f} TL "
          f"(aylık eğim: {tahmin['aylik_egim']:+,.0f} TL)")
    print(f"Son 3 ay ortalaması: {tahmin['hareketli_ortalama']:,.0f} TL")


if __name__ == "__main__":
    main()