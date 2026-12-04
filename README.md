# Kişisel Finans Analizörü

Banka hesap dökümünü okuyan, harcamaları otomatik kategorize eden, SQLite veritabanına kaydeden ve aylık rapor/grafik üreten bir Python projesi.

![Aylık gider](ciktilar/aylik_gider.png)

## Öne çıkanlar

- **OOP tasarım:** `Islem` (dataclass), `Hesap` (composition), soyut `Kural` sınıfı ve ondan türeyen kurallar (inheritance + polymorphism), `with` ile kullanılan `Veritabani` (context manager)
- **NumPy ile gerçekçi veri:** Poisson (harcama sıklığı), Gamma (harcama tutarı), Normal (fatura dalgalanması), kışın artan doğalgaz faturası
- **SQL:** parametreli sorgular (SQL injection'a karşı), `CASE WHEN`, `GROUP BY`, idempotent kayıt
- **Pandas + Matplotlib:** pivot tablo, ısı haritası, raporlama grafikleri
- **Testler:** pytest ile 9 otomatik test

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
├── main.py                    # pipeline: üret → kategorize et → kaydet → çiz
├── src/finans/
│   ├── modeller.py            # Islem, Hesap
│   ├── veri_uretici.py        # NumPy ile sahte döküm
│   ├── kategorilendirici.py   # Kural (ABC), GelirKurali, AnahtarKelimeKurali
│   ├── veritabani.py          # SQLite + SQL özet sorguları
│   └── analiz.py              # grafikler
├── tests/test_finans.py       # pytest
├── data/                      # üretilen CSV (veritabanı git'e eklenmez)
└── ciktilar/                  # grafikler
```

## Çalıştırma

```bash
pip install -r requirements.txt
python main.py        # tüm pipeline
python -m pytest      # testler
```

> Veriler tamamen sentetiktir (seed=42). Gerçek dökümünüzü `data/gercek/` klasörüne koyabilirsiniz; bu klasör `.gitignore` ile GitHub'a yüklenmez.

---

## English

A Python project that reads a bank statement, auto-categorizes transactions, stores them in SQLite, and produces monthly reports and charts.

**Highlights**

- **OOP:** dataclass model, composition, an abstract `Kural` (rule) class with polymorphic rule subclasses, and a context-manager database class
- **Data:** realistic synthetic data generated with NumPy (Poisson, Gamma, Normal)
- **SQL:** parameterized SQL queries, idempotent writes
- **Analysis:** Pandas pivot tables, Matplotlib charts
- **Tests:** 9 pytest tests

**Run:** `pip install -r requirements.txt`, then `python main.py`; tests with `python -m pytest`.

**Findings:** average monthly spending is 28,214 TL with 16,786 TL saved per month. Rent is the largest expense; groceries come next. Spending rises in winter because of the gas bill.