# Kişisel Finans Analizörü

Banka hesap dökümünü okuyan, harcamaları otomatik kategorize eden, SQLite veritabanına kaydeden ve aylık rapor/grafik üreten bir Python projesi.

![Aylık gider](ciktilar/aylik_gider.png)

## Öne çıkanlar

- **OOP tasarım:** `Islem` (dataclass), `Hesap` (composition), soyut `Kural` sınıfı ve ondan türeyen kurallar (inheritance + polymorphism), `with` ile kullanılan `Veritabani` (context manager)
- **Gerçek döküm desteği:** farklı banka formatlarını (tek tutar / borç-alacak) otomatik tanıyan okuyucular (Adapter + Factory), Türkçe sayı/tarih ve cp1254 kodlama desteği
- **NumPy ile gerçekçi veri:** Poisson (harcama sıklığı), Gamma (harcama tutarı), Normal (fatura dalgalanması), kışın artan doğalgaz faturası
- **SQL:** parametreli sorgular (SQL injection'a karşı), `CASE WHEN`, `GROUP BY`, idempotent kayıt
- **Pandas + Matplotlib:** pivot tablo, ısı haritası, raporlama grafikleri
- **Testler:** pytest ile 16 otomatik test

## Bulgular (12 aylık örnek veri)

| Metrik | Değer |
| --- | --- |
| Aylık ortalama gider | 28,214 TL |
| Aylık ortalama birikim | 16,786 TL |
| En büyük gider kalemi | Kira (180,888 TL) |
| Kira hariç en büyük kalem | Market (55,697 TL) |

- Ocak ve şubatta gider yükseliyor: doğalgaz faturası kışın yaklaşık 3 katına çıkıyor.
- Market harcaması şubat ve ekimde zirve yapıyor.

![Kategoriler](ciktilar/kategoriler.png)
![Isı haritası](ciktilar/isi_haritasi.png)

## Proje yapısı

```
kisisel-finans-analizoru/
├── main.py                    # pipeline: oku/üret → kategorize et → kaydet → çiz
├── src/finans/
│   ├── modeller.py            # Islem, Hesap
│   ├── okuyucular.py          # banka formatı okuyucuları
│   ├── veri_uretici.py        # NumPy ile sahte döküm
│   ├── kategorilendirici.py   # Kural (ABC), GelirKurali, AnahtarKelimeKurali
│   ├── veritabani.py          # SQLite + SQL özet sorguları
│   └── analiz.py              # grafikler
├── tests/test_finans.py       # pytest
├── data/                      # örnek CSV'ler (veritabanı git'e eklenmez)
└── ciktilar/                  # grafikler
```

## Çalıştırma

```bash
pip install -r requirements.txt
python main.py        # tüm pipeline
python -m pytest      # testler
```

## Kendi dökümünü kullanma

1. Bankandan hesap dökümünü CSV olarak indir (`;` ile ayrılmış).
2. Dosyayı `data/gercek/` klasörüne koy (birden fazla dosya olabilir).
3. `python main.py` çalıştır; format, sütun başlıklarından otomatik tanınır.

| Format | Sütunlar | Tarih |
| --- | --- | --- |
| A | İşlem Tarihi; Açıklama; Tutar | GG.AA.YYYY |
| B | Tarih; Açıklama; Borç; Alacak | GG/AA/YYYY |

Yeni bir format eklemek için `okuyucular.py`'da `DokumOkuyucu`'dan türeyen bir sınıf yazıp `OKUYUCULAR` listesine eklemek yeterli.

> `data/gercek/` `.gitignore`'da olduğu için GitHub'a yüklenmez. Repodaki örnek veriler tamamen sentetiktir (seed=42).

## Sınırlılıklar

- Birden fazla dosya birleştirilirken tekrar eden satırlar silinir. Aynı gün, aynı açıklama ve tutarla yapılmış iki gerçek işlem tek işlem sayılır.
- Kategorilendirme anahtar kelimeye dayalıdır; listede olmayan işyerleri "Diğer" kategorisine düşer.

---

## English

A Python project that reads a bank statement, auto-categorizes transactions, stores them in SQLite, and produces monthly reports and charts.

**Highlights**

- **OOP:** dataclass model, composition, an abstract rule class with polymorphic subclasses, and a database class used with `with` (context manager)
- **Real statements:** bank-format readers (Adapter + Factory) that auto-detect the format, with support for Turkish number/date formats and cp1254 encoding
- **Data:** realistic synthetic data generated with NumPy (Poisson, Gamma, Normal)
- **SQL:** parameterized queries, idempotent writes
- **Analysis:** Pandas pivot tables, Matplotlib charts
- **Tests:** 16 pytest tests

**Run:** `pip install -r requirements.txt`, then `python main.py`; tests with `python -m pytest`. To analyze your own statement, put the CSV files in `data/gercek/`.

**Findings:** average monthly spending is 28,214 TL with 16,786 TL saved per month. Rent is the largest expense; groceries come next. Spending rises in winter because of the gas bill.