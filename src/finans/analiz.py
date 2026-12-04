"""Raporlar için grafikler (matplotlib)."""

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

ANA_RENK = "#257de0"
IKINCIL_METIN = "#666666"
TL = FuncFormatter(lambda x, _: f"{x:,.0f}")


def _sadelestir(ax):
    """Gereksiz çerçeveleri kaldırır, ızgarayı silikleştirir."""
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="both", color="#e5e5e5", linewidth=0.8)
    ax.set_axisbelow(True)


def aylik_gider_grafigi(aylik):
    """aylik: ay, gider sütunlu DataFrame (Veritabani.aylik_ozet)."""
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(aylik["ay"], aylik["gider"], color=ANA_RENK, width=0.6)

    ortalama = aylik["gider"].mean()
    ax.axhline(ortalama, color=IKINCIL_METIN, linestyle="--", linewidth=1)

    ax.set_title(f"Aylık toplam gider (TL) · kesikli çizgi = ortalama ({ortalama:,.0f} TL)",
                 loc="left", fontweight="bold")
    ax.yaxis.set_major_formatter(TL)
    ax.tick_params(axis="x", rotation=45)
    _sadelestir(ax)
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    return fig


def kategori_grafigi(kategori):
    """kategori: kategori, toplam sütunlu DataFrame (Veritabani.kategori_ozet)."""
    veri = kategori.sort_values("toplam")          # en büyük en üstte görünsün
    fig, ax = plt.subplots(figsize=(10, 4.5))
    cubuklar = ax.barh(veri["kategori"], veri["toplam"], color=ANA_RENK, height=0.6)
    ax.bar_label(cubuklar, labels=[f"{x:,.0f}" for x in veri["toplam"]],
                 padding=4, color=IKINCIL_METIN)

    ax.set_title("Kategoriye göre toplam harcama (TL, 12 ay)", loc="left",
                 fontweight="bold")
    ax.xaxis.set_major_formatter(TL)
    _sadelestir(ax)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return fig


def isi_haritasi(islemler, haric=("Kira",)):
    """Ay × kategori harcama ısı haritası. islemler: Hesap.to_dataframe()."""
    df = islemler[(islemler["tutar"] < 0) & (~islemler["kategori"].isin(haric))].copy()
    df["ay"] = pd.to_datetime(df["tarih"]).dt.strftime("%Y-%m")
    tablo = df.pivot_table(index="ay", columns="kategori", values="tutar",
                           aggfunc="sum", fill_value=0).abs()

    fig, ax = plt.subplots(figsize=(10, 6))
    resim = ax.imshow(tablo, cmap="Blues", aspect="auto")
    ax.set_xticks(range(len(tablo.columns)), tablo.columns)
    ax.set_yticks(range(len(tablo.index)), tablo.index)

    esik = tablo.values.max() / 2
    for i in range(tablo.shape[0]):
        for j in range(tablo.shape[1]):
            deger = tablo.iat[i, j]
            renk = "white" if deger > esik else "#191919"
            ax.text(j, i, f"{deger / 1000:.1f}", ha="center", va="center",
                    color=renk, fontsize=8)

    ax.set_title("Aylık harcama, kategori bazında (bin TL, kira hariç)",
                 loc="left", fontweight="bold")
    fig.colorbar(resim, ax=ax, format=TL, label="TL")
    fig.tight_layout()
    return fig


    

def butce_grafigi(rapor):
    """Tek bir ayın bütçe kullanımı. rapor: Veritabani.butce_raporu'nun bir aylık kısmı."""
    veri = rapor.sort_values("kullanim_yuzde")
    ay = veri["ay"].iloc[0]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    cubuklar = ax.barh(veri["kategori"], veri["kullanim_yuzde"], color=ANA_RENK, height=0.6)
    etiketler = [f"%{y:.0f}  {d}" for y, d in zip(veri["kullanim_yuzde"], veri["durum"])]
    ax.bar_label(cubuklar, labels=etiketler, padding=4, color=IKINCIL_METIN)
    ax.axvline(100, color="#191919", linestyle="--", linewidth=1)

    ax.set_title(f"Bütçe kullanımı, {ay} (%, kesikli çizgi = limit)", loc="left",
                 fontweight="bold")
    ax.set_xlim(0, max(130, veri["kullanim_yuzde"].max() * 1.25))
    _sadelestir(ax)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return fig    