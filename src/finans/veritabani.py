"""SQLite veritabanı işlemleri."""

import sqlite3

import pandas as pd

TABLO_SQL = """
CREATE TABLE IF NOT EXISTS islemler (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    hesap     TEXT NOT NULL,
    tarih     TEXT NOT NULL,      -- 'YYYY-AA-GG'
    aciklama  TEXT NOT NULL,
    tutar     REAL NOT NULL,
    kategori  TEXT NOT NULL
)
"""

BUTCE_TABLO_SQL = """
CREATE TABLE IF NOT EXISTS butceler (
    kategori     TEXT PRIMARY KEY,
    aylik_limit  REAL NOT NULL CHECK (aylik_limit > 0)
)
"""

BUTCE_KAYDET_SQL = """
INSERT INTO butceler (kategori, aylik_limit) VALUES (?, ?)
ON CONFLICT (kategori) DO UPDATE SET aylik_limit = excluded.aylik_limit
"""

BUTCE_RAPORU_SQL = """
WITH aylik_harcama AS (
    SELECT
        strftime('%Y-%m', tarih) AS ay,
        kategori,
        -SUM(tutar)              AS harcama
    FROM islemler
    WHERE hesap = ? AND tutar < 0
    GROUP BY ay, kategori
)
SELECT
    a.ay,
    a.kategori,
    ROUND(a.harcama, 2)                          AS harcama,
    b.aylik_limit                                AS limit_tl,
    ROUND(100.0 * a.harcama / b.aylik_limit, 1)  AS kullanim_yuzde,
    CASE
        WHEN a.harcama > b.aylik_limit       THEN 'AŞILDI'
        WHEN a.harcama > 0.8 * b.aylik_limit THEN 'YAKIN'
        ELSE 'OK'
    END                                          AS durum
FROM aylik_harcama AS a
JOIN butceler AS b ON a.kategori = b.kategori
ORDER BY a.ay, kullanim_yuzde DESC
"""

AYLIK_OZET_SQL = """
SELECT
    strftime('%Y-%m', tarih)                          AS ay,
    ROUND(SUM(CASE WHEN tutar > 0 THEN tutar END), 2) AS gelir,
    ROUND(-SUM(CASE WHEN tutar < 0 THEN tutar END), 2) AS gider,
    ROUND(SUM(tutar), 2)                              AS net
FROM islemler
WHERE hesap = ?
GROUP BY ay
ORDER BY ay
"""

KATEGORI_OZET_SQL = """
SELECT
    kategori,
    COUNT(*)              AS adet,
    ROUND(-SUM(tutar), 2) AS toplam,
    ROUND(-AVG(tutar), 2) AS ortalama
FROM islemler
WHERE hesap = ? AND tutar < 0
GROUP BY kategori
ORDER BY toplam DESC
"""


class Veritabani:
    """with bloğuyla kullanılır: bağlantıyı açar, iş bitince kaydedip kapatır."""

    def __init__(self, yol):
        self.yol = yol
        self.baglanti = None

    def __enter__(self):
        self.baglanti = sqlite3.connect(self.yol)
        self.baglanti.execute(TABLO_SQL)
        self.baglanti.execute(BUTCE_TABLO_SQL)
        return self

    def __exit__(self, hata_tipi, hata, iz):
        if hata_tipi is None:
            self.baglanti.commit()      # sorun yoksa kaydet
        else:
            self.baglanti.rollback()    # hata varsa yarım işi geri al
        self.baglanti.close()
        return False                    # hatayı yutma, dışarı ilet

    def hesap_kaydet(self, hesap):
        """Hesabın eski kayıtlarını silip işlemlerini yeniden yazar."""
        self.baglanti.execute("DELETE FROM islemler WHERE hesap = ?", (hesap.ad,))
        satirlar = [
            (hesap.ad, i.tarih.isoformat(), i.aciklama, i.tutar, i.kategori)
            for i in hesap
        ]
        self.baglanti.executemany(
            "INSERT INTO islemler (hesap, tarih, aciklama, tutar, kategori) "
            "VALUES (?, ?, ?, ?, ?)",
            satirlar,
        )
        return len(satirlar)

    def sorgu(self, sql, parametreler=()):
        """Herhangi bir SELECT sorgusunun sonucunu DataFrame olarak döndürür."""
        return pd.read_sql_query(sql, self.baglanti, params=parametreler)

    def aylik_ozet(self, hesap_adi):
        return self.sorgu(AYLIK_OZET_SQL, (hesap_adi,))

    def kategori_ozet(self, hesap_adi):
        return self.sorgu(KATEGORI_OZET_SQL, (hesap_adi,))

    def butce_belirle(self, butceler):
        """{kategori: aylık limit} sözlüğünü kaydeder; kategori varsa limiti günceller."""
        self.baglanti.executemany(BUTCE_KAYDET_SQL, butceler.items())

    def butce_raporu(self, hesap_adi):
        """Her ay × bütçeli kategori için harcama, limit, kullanım yüzdesi ve durum."""
        return self.sorgu(BUTCE_RAPORU_SQL, (hesap_adi,))