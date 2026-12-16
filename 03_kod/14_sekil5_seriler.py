"""M001 — Şekil 5: hazne başına aylık ΔS serileri, ana kural K0 (küçük çoklu, 10 hazne).
Her panelde 16 üyeli topluluğun (S0–S3 × H0–H1 × V0–V1) P5–P95 bandı, medyanı ve işletimsel taban S0H0V0.
Hazneler Fig6 ile aynı sırada (q0 = S0 gözlem sayısı azalan); panel başlığında q0 ve ay sayısı.
Girdi: 04_sonuc/topluluk_dS.csv (09_topluluk.py), suzgec_ozet.csv. Çıktı: 05_sekiller/Fig5.*; sayilar.json 'sekil5_*'."""
import json
import sys
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parents[1]
SONUC, SEKIL = KOK / "04_sonuc", KOK / "05_sekiller"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sekil_kalite import INK, INK2, MM, PALET, TAM, kaydet, stil  # noqa: E402

ETIKET = {"Keban": "Keban", "Karakaya": "Karakaya", "Ataturk": "Atatürk", "Birecik": "Birecik", "Ilisu": "Ilısu",
          "Tisrin": "Tishrin", "Tabka_Esad": "Tabqa", "Musul": "Mosul", "Haditha": "Haditha", "Tharthar": "Tharthar"}
ULKE_AD = {"TR": "TR", "SY": "SY", "IQ": "IQ"}


def main():
    stil()
    d = pd.read_csv(SONUC / "topluluk_dS.csv")
    d = d[d.kural == "K0"].copy()
    d["t"] = pd.to_datetime(d["ay"] + "-15")
    q0 = pd.read_csv(SONUC / "suzgec_ozet.csv").set_index("hazne")["S0"]
    tam_ay = d.groupby(["hazne", "t"]).size()
    tam_ay = tam_ay[tam_ay == 16].reset_index().hazne.unique()
    # Fig6 ile aynı: 16 üyenin ortak ayı olmayan hazneler (Birecik, Ilısu) dışarıda, şekil altında belirtilir
    hazne = [h for h in q0.sort_values(ascending=False).index if h in set(tam_ay)]
    eksik = [h for h in q0.index if h in set(d.hazne) and h not in hazne]

    fig, eks = plt.subplots(2, 4, figsize=(TAM, 88 * MM), sharex=True)
    ozet = {}
    for ax, h in zip(eks.flat, hazne):
        x = d[d.hazne == h]
        g = x.groupby("t")["dS_hm3"]
        # band yalnız 16 üyenin hepsinin olduğu aylarda
        tam = g.size()[g.size() == 16].index
        q = g.quantile([0.05, 0.5, 0.95]).unstack().loc[tam]
        # eksik aylar köprülenmesin: tam aylık ızgara, boş ay = NaN
        izgara = pd.date_range(d.t.min(), d.t.max(), freq="MS") + pd.Timedelta(days=14)
        q = q.reindex(izgara)
        taban = x[(x.S == "S0") & (x.H == "H0") & (x.V == "V0")].set_index("t")["dS_hm3"].sort_index()
        ax.fill_between(q.index, q[0.05], q[0.95], color=PALET[0], alpha=0.25, lw=0, step="mid", label="Ensemble P5–P95")
        ax.plot(q.index, q[0.5], color=PALET[0], lw=0.9, drawstyle="steps-mid", label="Ensemble median")
        ax.plot(taban.index, taban.values, ls="none", marker="o", ms=2.2, mfc="white", mec=INK, mew=0.5,
                label="Operational (S0H0V0)")
        ax.axhline(0, color=INK2, lw=0.4)
        ulke = x.ulke.iloc[0]
        ax.set_title(f"{ETIKET[h]}, {ULKE_AD[ulke]}  (q0 {int(q0[h])}, n {len(tam)})", fontsize=6.2, loc="left", pad=2)
        ax.tick_params(labelsize=5.8)
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.set_xlim(d.t.min() - pd.Timedelta(days=20), d.t.max() + pd.Timedelta(days=20))
        gen = (q[0.95] - q[0.05]).dropna()
        ozet[h] = {"n_ay": int(len(tam)), "band_medyan_hm3": round(float(gen.median()), 0) if len(gen) else None}
    for ax in eks.flat[len(hazne):]:
        ax.set_visible(False)
    for ax in eks[:, 0]:
        ax.set_ylabel(r"ΔS (hm$^3$ month$^{-1}$)", fontsize=6.4)
    tut, ad = eks.flat[0].get_legend_handles_labels()
    fig.legend(tut, ad, loc="lower center", ncol=3, fontsize=6.2, handlelength=1.4, frameon=False, bbox_to_anchor=(0.5, 0.0))
    fig.subplots_adjust(left=0.075, right=0.985, top=0.94, bottom=0.11, wspace=0.38, hspace=0.30)
    kaydet(fig, "Fig5", SEKIL)

    say = json.load(open(SONUC / "sayilar.json"))
    say.update({"sekil5_hazne_sayisi": len(hazne), "sekil5_disarida": ", ".join(ETIKET[h] for h in eksik),
                "sekil5_band_medyan_hm3": {ETIKET[h]: v["band_medyan_hm3"] for h, v in ozet.items()},
                "sekil5_n_ay": {ETIKET[h]: v["n_ay"] for h, v in ozet.items()}})
    json.dump(say, open(SONUC / "sayilar.json", "w"), ensure_ascii=False, indent=1)
    print("Fig5:", ozet)


if __name__ == "__main__":
    main()
