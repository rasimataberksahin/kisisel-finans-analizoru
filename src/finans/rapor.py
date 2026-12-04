"""Tek dosyalık, paylaşılabilir HTML rapor üretir."""

import base64
import html
from datetime import datetime

STIL = """
body { font-family: system-ui, sans-serif; max-width: 960px; margin: 32px auto;
       padding: 0 16px; color: #191919; background: #ffffff; }
h1 { margin-bottom: 4px; }
.tarih { color: #666666; margin-top: 0; }
.kartlar { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; }
.kart { border: 1px solid #e5e5e5; border-radius: 8px; padding: 12px; }
.kart .deger { font-size: 22px; font-weight: 600; }
.kart .etiket { color: #666666; font-size: 13px; }
table { border-collapse: collapse; width: 100%; font-size: 14px; margin: 8px 0 24px; }
th, td { border-bottom: 1px solid #e5e5e5; padding: 6px 8px; text-align: left; }
th { background: #f7f7f7; }
img { max-width: 100%; margin: 8px 0 24px; }
"""


def _resim_gom(yol):
    """PNG'yi base64 metne çevirip HTML'in içine gömer; rapor tek dosya kalır."""
    veri = base64.b64encode(yol.read_bytes()).decode("ascii")
    return f'<img src="data:image/png;base64,{veri}" alt="{html.escape(yol.stem)}">'


def html_rapor_yaz(yol, ozet, tablolar, resimler):
    """ozet: {etiket: değer}, tablolar: {başlık: DataFrame}, resimler: PNG yolları."""
    kartlar = "".join(
        f'<div class="kart"><div class="deger">{html.escape(str(deger))}</div>'
        f'<div class="etiket">{html.escape(etiket)}</div></div>'
        for etiket, deger in ozet.items()
    )
    bolumler = "".join(
        f"<h2>{html.escape(baslik)}</h2>"
        + df.to_html(index=False, border=0, float_format=lambda x: f"{x:,.2f}")
        for baslik, df in tablolar.items()
    )
    gorseller = "".join(_resim_gom(r) for r in resimler)

    sayfa = f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Finans Raporu</title>
<style>{STIL}</style>
</head>
<body>
<h1>Kişisel Finans Raporu</h1>
<p class="tarih">Oluşturulma: {datetime.now():%d.%m.%Y %H:%M}</p>
<div class="kartlar">{kartlar}</div>
<h2>Grafikler</h2>
{gorseller}
{bolumler}
</body>
</html>"""
    yol.write_text(sayfa, encoding="utf-8")
    return yol