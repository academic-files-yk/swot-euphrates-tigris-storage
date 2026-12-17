"""M001 — Şekil 3: dış bölge (ABD, USGS) S süzgeç topluluğunun yer doğrulaması.
(a) göl başına ubRMSE, (b) göl başına aylık seviye değişimi RMSE (Δh_ay; göreli ΔS'nin vekili),
(c) göl q0 oranı ↔ ubRMSE(S) − ubRMSE(S0) (aktarım, keşif). S1k3 yalnız duyarlılık → şekle girmez.
Girdi: 04_sonuc/dis_bolge_gol.csv (08_dis_bolge.py). Çıktı: 05_sekiller/Fig3.*; sayilar.json 'sekil3_*'."""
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

SZ = ["S0", "S1", "S2", "S3"]
AD = {"S0": "S0", "S1": "S1", "S2": "S2*", "S3": "S3"}


def kutu(ax, g, alan, ylab):
    rng = np.random.default_rng(42)
    veri = [g.loc[g.suzgec == s, alan].dropna().values * 100 for s in SZ]
    ax.boxplot(veri, positions=range(4), widths=0.5, showfliers=False, medianprops=dict(color=INK, lw=1.0),
               boxprops=dict(color=INK2, lw=0.6), whiskerprops=dict(color=INK2, lw=0.6),
               capprops=dict(color=INK2, lw=0.6))
    for i, v in enumerate(veri):
        ax.scatter(i + rng.uniform(-0.17, 0.17, len(v)), v, s=6, color=PALET[i], alpha=0.75, lw=0, zorder=3)
    ax.set_xticks(range(4))
    ax.set_xticklabels([f"{AD[s]}\n(n={len(v)})" for s, v in zip(SZ, veri)])
    ax.set_ylabel(ylab)
    ax.set_yscale("log")
    ax.set_yticks([3, 10, 30, 100, 300])
    ax.set_yticklabels(["3", "10", "30", "100", "300"])
    ax.minorticks_off()
    ax.grid(axis="y", which="major")
    return [float(np.median(v)) for v in veri]


def main():
    stil()
    g = pd.read_csv(SONUC / "dis_bolge_gol.csv")
    g["suzgec"] = g["suzgec"].astype(str)
    fig, axs = plt.subplots(1, 3, figsize=(TAM, 62 * MM), gridspec_kw=dict(width_ratios=[1, 1, 1.15]))
    med_ub = kutu(axs[0], g, "ubrmse_m", "Water-level ubRMSE (cm)")
    baslik(axs[0], "a", "Level error vs. USGS gauges")
    med_dh = kutu(axs[1], g, "rmse_dh_ay_m", "RMSE of monthly level change (cm)")
    baslik(axs[1], "b", "Monthly change error")

    ax = axs[2]
    s0 = g[g.suzgec == "S0"].set_index("lake_id")["ubrmse_m"]
    rho = {}
    from scipy.stats import spearmanr
    stil_n = {"S1": dict(marker="o", s=10, color=PALET[1], lw=0, alpha=0.85),
              "S3": dict(marker="^", s=14, facecolors="none", edgecolors=PALET[3], lw=0.8)}
    for i, s in [(1, "S1"), (3, "S3")]:
        d = g[g.suzgec == s].set_index("lake_id")
        fark = (d["ubrmse_m"] - s0).dropna() * 100
        q = d.loc[fark.index, "q0_oran"]
        ax.scatter(q, fark, label=AD[s], **stil_n[s])
        rho[s] = spearmanr(q, fark)
    ax.axhline(0, color=INK2, lw=0.6)
    ax.set_xlabel("Share of quality-flag-0 observations")
    ax.set_ylabel("ubRMSE(filter) − ubRMSE(S0) (cm)")
    ax.set_yscale("symlog", linthresh=1)
    ax.set_yticks([-100, -10, -1, 0, 1, 10, 100])
    ax.set_yticklabels(["−100", "−10", "−1", "0", "1", "10", "100"])
    ax.set_ylim(-200, 150)
    ax.minorticks_off()
    ax.grid(axis="y")
    ax.legend(loc="lower right", handletextpad=0.2, markerscale=1.3)
    baslik(ax, "c", "Gain/loss vs. official filter")
    fig.tight_layout(w_pad=1.2)
    kaydet(fig, "Fig3", SEKIL)

    def yuv1(x):  # yarım-yukarı; Tablo 2a'daki m cinsinden değerle aynı kural (2026-12-17)
        from decimal import Decimal, ROUND_HALF_UP
        return float(Decimal(repr(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))

    say = json.load(open(SONUC / "sayilar.json"))
    for s, m1, m2 in zip(SZ, med_ub, med_dh):
        say[f"sekil3_ubrmse_med_cm_{s}"] = yuv1(m1)
        say[f"sekil3_rmse_dh_med_cm_{s}"] = yuv1(m2)
    for s, r in rho.items():
        say[f"sekil3_rho_q0_fark_{s}"] = round(float(r.statistic), 2)
        say[f"sekil3_p_q0_fark_{s}"] = round(float(r.pvalue), 3)
    json.dump(say, open(SONUC / "sayilar.json", "w"), ensure_ascii=False, indent=1)
    print("Fig3 medyan ubRMSE cm", dict(zip(SZ, [round(m, 1) for m in med_ub])),
          "Δh", dict(zip(SZ, [round(m, 1) for m in med_dh])),
          "rho", {s: (round(float(r.statistic), 2), round(float(r.pvalue), 3)) for s, r in rho.items()})


if __name__ == "__main__":
    main()
