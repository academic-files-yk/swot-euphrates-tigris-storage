"""M001 — Şekil 7 (H3): ülke ve havza yıllık ΔS, ana kural K0, küme 'tum'.
(a) Birim × yıl (2024, 2025, 2026 kısmi) için 16 üyeli topluluğun medyanı ve P5–P95 aralığı + işletimsel taban S0H0V0.
    Birimdeki hazneler 10_yillik.py ile aynı (yillik_H3.csv 'hazneler'); 2026'da her hazne × üye yoksa nokta boş.
(b) H3 farkı ΔS2025 − ΔS2024: medyan ve P5–P95; dolu işaret = 16 üyenin hepsinde işaret aynı (isaret_saglam).
Girdi: 04_sonuc/yillik_dS.csv, yillik_H3.csv (10_yillik.py). Çıktı: 05_sekiller/Fig7.*; sayilar.json 'sekil7_*'."""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parents[1]
SONUC, SEKIL = KOK / "04_sonuc", KOK / "05_sekiller"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sekil_kalite import INK, INK2, MM, PALET, TAM, baslik, kaydet, stil  # noqa: E402

BIRIM = ["TR", "SY", "IQ", "Havza"]
BIRIM_AD = {"TR": "Türkiye", "SY": "Syria", "IQ": "Iraq", "Havza": "Basin"}
YIL = [2024, 2025, 2026]
YIL_STIL = {2024: dict(color=PALET[0], marker="o"), 2025: dict(color=PALET[1], marker="s"),
            2026: dict(color=PALET[5], marker="D")}


def main():
    stil()
    y = pd.read_csv(SONUC / "yillik_dS.csv")
    y = y[y.kural == "K0"]
    h3 = pd.read_csv(SONUC / "yillik_H3.csv")
    h3 = h3[(h3.kural == "K0") & (h3.kume == "tum")].set_index("birim").loc[BIRIM]

    fig, (a, b) = plt.subplots(1, 2, figsize=(TAM, 62 * MM), gridspec_kw=dict(width_ratios=[1.7, 1]))
    ozet = {}
    for i, br in enumerate(BIRIM):
        hz = h3.loc[br, "hazneler"].split("+")
        t = y[y.hazne.isin(hz)].pivot_table(index=["S", "H", "V"], columns="yil", values="dS_hm3",
                                            aggfunc=["sum", "count"])
        for j, yil in enumerate(YIL):
            v = t[("sum", yil)] / 1000
            tam = bool((t[("count", yil)] == len(hz)).all()) and len(t) == 16
            x = i + (j - 1) * 0.22
            m, lo, hi = np.median(v), np.percentile(v, 5), np.percentile(v, 95)
            st = YIL_STIL[yil]
            a.plot([x, x], [lo, hi], color=st["color"], lw=1.1, solid_capstyle="butt")
            a.plot(x, m, ls="none", marker=st["marker"], ms=4, mec=st["color"],
                   mfc=st["color"] if tam else "white", mew=0.8,
                   label=f"{yil}" + ("" if yil < 2026 else " (Jan–Nov)") if i == 0 else None)
            tb = v.loc[("S0", "H0", "V0")]
            a.plot(x + 0.07, tb, ls="none", marker="x", ms=3.2, color=INK, mew=0.8,
                   label="Operational (S0H0V0)" if i == 0 and j == 0 else None)
            ozet[f"{br}_{yil}"] = {"medyan_km3": round(float(m), 2), "p5": round(float(lo), 2),
                                   "p95": round(float(hi), 2), "tam": tam}
    a.axhline(0, color=INK2, lw=0.5)
    a.set_xticks(range(len(BIRIM)))
    a.set_xticklabels([f"{BIRIM_AD[br]}\n({int(h3.loc[br, 'n_hazne'])} res.)" for br in BIRIM])
    a.set_ylabel(r"Annual ΔS (km$^3$)")
    a.legend(loc="lower left", fontsize=5.8, frameon=False, handlelength=1.0, ncol=2)
    baslik(a, "a", "Annual storage change, ensemble P5–P95")

    for i, br in enumerate(BIRIM):
        r = h3.loc[br]
        m, lo, hi = r.d_medyan_hm3 / 1000, r.d_p5 / 1000, r.d_p95 / 1000
        b.plot([lo, hi], [i, i], color=INK, lw=1.1, solid_capstyle="butt")
        b.plot(m, i, ls="none", marker="o", ms=4.5, mec=INK, mfc=INK if r.isaret_saglam else "white", mew=0.8)
        b.text(1.02, i, f"{int(r.n_negatif)}/16", fontsize=6, color=INK2, ha="left", va="center",
               transform=b.get_yaxis_transform())
    b.axvline(0, color=INK2, lw=0.5)
    b.text(1.02, -0.55, "< 0", fontsize=6, color=INK2, ha="left", va="center", style="italic",
           transform=b.get_yaxis_transform())
    b.set_yticks(range(len(BIRIM)))
    b.set_yticklabels([BIRIM_AD[br] for br in BIRIM])
    b.set_ylim(len(BIRIM) - 0.4, -0.6)
    b.set_xlabel(r"ΔS$_{2025}$ − ΔS$_{2024}$ (km$^3$)")
    baslik(b, "b", "H3: sign of the 2025 − 2024 change")
    fig.subplots_adjust(left=0.08, right=0.95, top=0.90, bottom=0.2, wspace=0.32)
    kaydet(fig, "Fig7", SEKIL)

    say = json.load(open(SONUC / "sayilar.json"))
    say.update({"sekil7_yillik": ozet,
                "sekil7_H3_saglam": [BIRIM_AD[br] for br in BIRIM if bool(h3.loc[br, "isaret_saglam"])]})
    json.dump(say, open(SONUC / "sayilar.json", "w"), ensure_ascii=False, indent=1)
    print("Fig7:", ozet)


if __name__ == "__main__":
    main()
