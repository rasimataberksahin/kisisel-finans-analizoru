"""Projenin giriş noktası: döküm oku/üret → kategorize et → kaydet → analiz et → raporla.

Kullanım örnekleri:
    python main.py
    python main.py --girdi data/gercek --cikti raporlar
    python main.py --seed 7 --ay-sayisi 24 -v
"""

import argparse
import logging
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
from finans.rapor import html_rapor_yaz
from finans.veri_uretici import banka_formatlarinda_yaz, dokum_uret
from finans.veritabani import Veritabani

VERI = KOK / "data"
HESAP_ADI = "Ziraat"

# Kategori başına aylık bütçe limitleri (TL)
BUTCELER = {
    "Market": 4500,
    "Restoran": 1800,
    "Ulaşım": 2500,
    "Fatura": 2000,
    "Eğlence": 1000,
    "Giyim": 1200,
}

log = logging.getLogger("finans")


def argumanlari_oku(argv=None):
    """Komut satırı argümanlarını okur. argv=None ise sys.argv kullanılır."""
    ayristirici = argparse.ArgumentParser(description="Kişisel finans analizörü")
    ayristirici.add_argument("--girdi", type=Path, default=VERI / "gercek",
                             help="banka dökümü CSV'lerinin klasörü (boşsa örnek veri üretilir)")
    ayristirici.add_argument("--cikti", type=Path, default=KOK / "ciktilar",
                             help="grafik, CSV ve HTML raporun yazılacağı klasör")
    ayristirici.add_argument("--veritabani", type=Path, default=VERI / "finans.db",
                             help="SQLite dosyasının yolu")
    ayristirici.add_argument("--seed", type=int, default=42,
                             help="örnek veri için rastgelelik tohumu")
    ayristirici.add_argument("--ay-sayisi", type=int, default=12,
                             help="örnek veri kaç ay olsun")
    ayristirici.add_argument("-v", "--ayrintili", action="store_true",
                             help="hata ayıklama loglarını da göster")
    return ayristirici.parse_args(argv)


def veri_yukle(girdi, seed, ay_sayisi):
    """girdi klasöründe CSV varsa onları okur, yoksa örnek döküm üretir."""
    dosyalar = sorted(girdi.glob("*.csv"))
    if dosyalar:
        log.info("Gerçek döküm okunuyor (%d dosya)", len(dosyalar))
        parcalar = []
        for yol in dosyalar:
            parca = otomatik_oku(yol)
            log.debug("%s: %d satır", yol.name, len(parca))
            parcalar.append(parca)
        df = pd.concat(parcalar, ignore_index=True)
        tekrar = df.duplicated().sum()
        if tekrar:
            log.warning("%d tekrar eden satır silindi", tekrar)
        df = df.drop_duplicates()
        return df.sort_values("tarih", kind="stable", ignore_index=True)

    log.info("Girdi klasöründe CSV yok, örnek döküm üretiliyor (seed=%d, %d ay)",
             seed, ay_sayisi)
    df = dokum_uret(ay_sayisi=ay_sayisi, seed=seed)
    df.to_csv(VERI / "ornek_dokum.csv", index=False)
    banka_formatlarinda_yaz(df, VERI / "ornekler")
    return df


def main(argv=None):
    args = argumanlari_oku(argv)
    logging.basicConfig(
        level=logging.WARNING,                       # diğer kütüphaneler sadece uyarı versin
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
    )
    log.setLevel(logging.DEBUG if args.ayrintili else logging.INFO)
    args.cikti.mkdir(parents=True, exist_ok=True)
    args.veritabani.parent.mkdir(parents=True, exist_ok=True)

    df = veri_yukle(args.girdi, args.seed, args.ay_sayisi)

    log.info("İşlemler kategorize ediliyor")
    hesap = Hesap.dataframe_den(HESAP_ADI, df)
    sayilar = Kategorilendirici.varsayilan().uygula(hesap)
    log.debug("Kategori sayıları: %s", dict(sayilar))
    if sayilar.get("Diğer", 0):
        log.warning("%d işlem hiçbir kurala uymadı ('Diğer')", sayilar["Diğer"])

    log.info("Veritabanına yazılıyor: %s", args.veritabani)
    with Veritabani(args.veritabani) as db:
        db.hesap_kaydet(hesap)
        db.butce_belirle(BUTCELER)
        aylik = db.aylik_ozet(HESAP_ADI)
        kategori = db.kategori_ozet(HESAP_ADI)
        butce = db.butce_raporu(HESAP_ADI)

    islemler = hesap.to_dataframe()
    anormal = icgoruler.anormal_harcamalar(islemler)
    duzenli = icgoruler.duzenli_odemeler(islemler)
    tahmin = icgoruler.gider_tahmini(aylik)
    son_ay_butce = butce[butce["ay"] == butce["ay"].max()]

    log.info("Grafikler çiziliyor")
    grafikler = {
        "aylik_gider.png": analiz.aylik_gider_grafigi(aylik),
        "kategoriler.png": analiz.kategori_grafigi(kategori),
        "isi_haritasi.png": analiz.isi_haritasi(islemler),
        "butce_son_ay.png": analiz.butce_grafigi(son_ay_butce),
    }
    for dosya_adi, fig in grafikler.items():
        fig.savefig(args.cikti / dosya_adi, dpi=150)

    anormal.to_csv(args.cikti / "anormal_harcamalar.csv", index=False)
    duzenli.to_csv(args.cikti / "duzenli_odemeler.csv")
    butce.to_csv(args.cikti / "butce_raporu.csv", index=False)

    ozet = {
        "İşlem sayısı": len(hesap),
        "Aylık ortalama gider": f"{aylik['gider'].mean():,.0f} TL",
        "Aylık ortalama birikim": f"{aylik['net'].mean():,.0f} TL",
        "Anormal harcama": len(anormal),
        "Düzenli ödeme (yıllık)": f"{duzenli['yillik_maliyet'].sum():,.0f} TL",
        "Gelecek ay tahmini": f"{tahmin['trend_tahmini']:,.0f} TL",
    }
    tablolar = {
        f"Bütçe durumu ({son_ay_butce['ay'].iloc[0]})": son_ay_butce.drop(columns="ay"),
        "Kategoriye göre harcama": kategori,
        "Düzenli ödemeler": duzenli.reset_index(),
        "Anormal harcamalar (ilk 10)": anormal.head(10),
        "Aylık özet": aylik,
    }
    rapor_yolu = html_rapor_yaz(
        args.cikti / "rapor.html", ozet, tablolar,
        [args.cikti / ad for ad in grafikler],
    )

    print()
    for etiket, deger in ozet.items():
        print(f"{etiket:<24}{deger}")
    print()
    print(son_ay_butce.drop(columns="ay").to_string(index=False))
    print()
    log.info("Rapor hazır: %s", rapor_yolu)


if __name__ == "__main__":
    main()