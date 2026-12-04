# Kişisel Finans Analizörü

![Testler](https://github.com/rasimataberksahin/kisisel-finans-analizoru/actions/workflows/testler.yml/badge.svg)

Banka hesap dökümünü okuyan, harcamaları otomatik kategorize eden, SQLite veritabanına kaydeden, anormal harcamaları ve düzenli ödemeleri bulan, bütçe aşımlarını raporlayan, gelecek ayın giderini tahmin eden ve tek dosyalık bir HTML rapor üreten Python projesi.

![Aylık gider](ciktilar/aylik_gider.png)

## Öne çıkanlar

- **OOP tasarım:** `Islem` (dataclass), `Hesap` (composition), soyut `Kural` sınıfı ve ondan türeyen kurallar (inheritance + polymorphism), `with` ile kullanılan `Veritabani` (context manager)
- **Gerçek döküm desteği:** farklı banka formatlarını (tek tutar / borç-alacak) otomatik tanıyan okuyucular (Adapter + Factory), Türkçe sayı/tarih ve cp1254 kodlama desteği
- **Akıllı analizler:** kategori bazında IQR ile anormal harcama tespiti, düzenli ödemeleri (kira, fatura, abonelik) otomatik bulma, doğrusal trend (`np.polyfit`) ve hareketli ortalama ile gider tahmini
- **Bütçe sistemi:** kategori başına aylık limit, her ay için AŞILDI / YAKIN / OK uyarısı
- **SQL:** iki tablo, `JOIN`, CTE (`WITH`), UPSERT (`ON CONFLICT`), `CHECK` kısıtı, `CASE WHEN`, parametreli sorgular (SQL injection'a karşı), idempotent kayıt
- **Profesyonel altyapı:** `argparse` ile komut satırı, `logging`, grafikleri gömülü tek dosyalık HTML rapor, GitHub Actions ile otomatik test (CI)
- **NumPy ile gerçekçi veri:** Poisson (harcama sıklığı), Gamma (harcama tutarı), Normal (fatura dalgalanması), kışın artan doğalgaz faturası
- **Pandas + Matplotlib:** `groupby().transform()`, named aggregation, pivot tablo, ısı haritası
- **Testler:** pytest ile 26 otomatik test

## Bulgular (12 aylık örnek veri)

| Metrik | Değer |
| --- | --- |
| Aylık ortalama gider | 28,214 TL |
| Aylık ortalama birikim | 16,786 TL |
| En büyük gider kalemi | Kira (180,888 TL) |
| Kira hariç en büyük kalem | Market (55,697 TL) |
| Anormal harcama | 19 işlem |
| Düzenli ödemeler | 5 adet, yıllık 198,703 TL |
| En sık aşılan bütçeler | Restoran ve Market (12 ayın 6'sında) |
| Gelecek ay tahmini | 28,495 TL |

- Ocak ve şubatta gider yükseliyor: doğalgaz faturası kışın yaklaşık 3 katına çıkıyor. Bu faturalar anormal harcama olarak da işaretleniyor.
- Market harcaması şubat ve ekimde zirve yapıyor.
- Düzenli ödemeler (kira, elektrik, telefon, Netflix, Spotify) hiçbir kural yazılmadan, sadece tarih ve tutar düzeninden bulunuyor.
- Son ayda (Kasım 2026) restoran bütçesi %134 ile aşıldı; market %92 ile sınıra yakın.
- Trend eğimi aylık yalnızca +43 TL: giderler yıl boyunca istikrarlı.

![Bütçe](ciktilar/butce_son_ay.png)
![Kategoriler](ciktilar/kategoriler.png)
![Isı haritası](ciktilar/isi_haritasi.png)

## Nasıl çalışıyor

**Anormal harcama (IQR):** Her kategori kendi içinde değerlendirilir. Sınır = Q3 + 1.5 × (Q3 − Q1). Ortalama ve standart sapma yerine çeyrekler kullanılır, çünkü uç değerler ortalamayı kendine çeker; çeyrekler bundan etkilenmez. 8'den az işlemi olan kategorilerde karar verilmez.

**Düzenli ödeme:** Açıklamadaki sayılar silinip işyeri bazında gruplanır. Bir işyerinin ödemesi şu dört koşulu birden sağlıyorsa düzenli sayılır: en az 3 ayda geçmesi, ayda en fazla bir kez olması, gün sapmasının 3'ü geçmemesi ve tutar değişkenlik katsayısının %25'in altında kalması.

**Bütçe:** Limitler `butceler` tablosunda tutulur (UPSERT ile güncellenir, `CHECK` negatif limiti reddeder). Rapor, aylık × kategori harcamalarını bir CTE'de hesaplayıp `JOIN` ile limitlerle birleştirir. Limitin %80'ini geçen harcama "YAKIN", limiti geçen "AŞILDI" olarak işaretlenir.

**Tahmin:** Aylık giderlere en küçük kareler doğrusu oturtulur ve bir sonraki aya uzatılır. Sonuç, son 3 ayın ortalamasıyla karşılaştırılır.

## Proje yapısı

```
kisisel-finans-analizoru/
├── main.py                    # komut satırı + pipeline: oku/üret → kategorize et → kaydet → analiz et → raporla
├── src/finans/
│   ├── modeller.py            # Islem, Hesap
│   ├── okuyucular.py          # banka formatı okuyucuları
│   ├── veri_uretici.py        # NumPy ile sahte döküm
│   ├── kategorilendirici.py   # Kural (ABC), GelirKurali, AnahtarKelimeKurali
│   ├── veritabani.py          # SQLite: işlemler + bütçeler, SQL raporları
│   ├── icgoruler.py           # anormal harcama, düzenli ödeme, tahmin
│   ├── analiz.py              # grafikler
│   └── rapor.py               # tek dosyalık HTML rapor
├── tests/test_finans.py       # pytest
├── .github/workflows/         # her yüklemede testleri çalıştıran CI
├── data/                      # örnek CSV'ler (veritabanı git'e eklenmez)
└── ciktilar/                  # grafikler, rapor CSV'leri, rapor.html
```

## Çalıştırma

```bash
pip install -r requirements.txt
python main.py        # tüm pipeline
python -m pytest      # testler
```

Çalışma bitince `ciktilar/rapor.html` dosyası oluşur. Grafikler dosyanın içine gömülü olduğu için tek başına açılabilir ve paylaşılabilir.

## Komut satırı

```bash
python main.py --help                                  # bütün seçenekler
python main.py --girdi data/gercek --cikti raporlar    # kendi dökümün, başka çıktı klasörü
python main.py --seed 7 --ay-sayisi 24 -v              # farklı örnek veri, ayrıntılı log
```

| Seçenek | Varsayılan | Açıklama |
| --- | --- | --- |
| `--girdi` | `data/gercek` | Banka dökümü CSV'lerinin klasörü; boşsa örnek veri üretilir |
| `--cikti` | `ciktilar` | Grafik, CSV ve HTML raporun yazılacağı klasör |
| `--veritabani` | `data/finans.db` | SQLite dosyası |
| `--seed` | `42` | Örnek veri için rastgelelik tohumu |
| `--ay-sayisi` | `12` | Örnek veri kaç ay olsun |
| `-v` | kapalı | Hata ayıklama (DEBUG) loglarını da göster |

Bütçe limitleri `main.py`'ın başındaki `BUTCELER` sözlüğünden değiştirilebilir.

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
- Mevsimsel ödemeler (ör. doğalgaz) tutarı çok değiştiği için düzenli ödeme olarak yakalanmaz.
- Bütçe raporu INNER JOIN kullanır: bir ay hiç harcama yapılmayan kategori o ayın raporunda görünmez.
- Tahmin 12 aylık veriye dayanan basit bir doğrusal modeldir; mevsimselliği hesaba katmaz.

---

## English

A Python project that reads a bank statement, auto-categorizes transactions, stores them in SQLite, detects unusual spending and recurring payments, tracks monthly budgets, forecasts next month's spending, and produces charts plus a single-file HTML report.

**Highlights**

- **OOP:** dataclass model, composition, an abstract rule class with polymorphic subclasses, and a database class used with `with` (context manager)
- **Real statements:** bank-format readers (Adapter + Factory) that auto-detect the format, with support for Turkish number/date formats and cp1254 encoding
- **Insights:** per-category IQR outlier detection, automatic detection of recurring payments, and a spending forecast using a linear trend (`np.polyfit`) and a moving average
- **Budgets:** monthly limit per category, with an over / near / ok status for each month
- **SQL:** two tables, `JOIN`, a CTE, UPSERT, a `CHECK` constraint, parameterized queries, idempotent writes
- **Engineering:** `argparse` CLI, `logging`, a self-contained HTML report, and GitHub Actions CI
- **Tests:** 26 pytest tests

**Run:** `pip install -r requirements.txt`, then `python main.py` (see `python main.py --help` for options); tests with `python -m pytest`. To analyze your own statement, put the CSV files in `data/gercek/`.

**Findings:** average monthly spending is 28,214 TL with 16,786 TL saved per month. The project flags 19 unusual transactions, finds 5 recurring payments (198,703 TL per year), and shows that the restaurant and grocery budgets were exceeded in 6 of 12 months. Next month's forecast is 28,495 TL.