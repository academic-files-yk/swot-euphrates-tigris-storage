"""M001 — Şekil 2: iş akışı. Girdiler → üç bileşen (S süzgeç × H hipsometri × V dikey) → 16 üyeli topluluk → çıktılar
(ANOVA payı Fig6, hazne serileri Fig5, ülke/havza yıllık ΔS + H3 Fig7–8); doğrulama kolları (ABD dış bölge Fig3, ATL13 Fig4).
Siyah-beyaz uyumlu: yalnız gri dolgu + çizgi türü. Kutulardaki sayılar sayilar.json ve 04_sonuc tablolarından.
Girdi: 04_sonuc/sayilar.json, dis_bolge_gol.csv. Çıktı: 05_sekiller/Fig2.*; sayilar.json 'sekil2_*'."""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch

KOK = Path(__file__).resolve().parents[1]
SONUC, SEKIL = KOK / "04_sonuc", KOK / "05_sekiller"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sekil_kalite import INK, INK2, MM, TAM, kaydet, stil  # noqa: E402

GRI = {"girdi": "white", "bilesen": "#d9d9d9", "topluluk": "#9e9e9e", "cikti": "white", "dogrulama": "#f0f0f0"}


def kutu(ax, x, y, w, h, metin, tur, fs=5.6, kalin=False, kesikli=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.8", fc=GRI[tur], ec=INK,
                                lw=0.9 if kalin else 0.6, ls=(0, (3, 2)) if kesikli else "-"))
    ax.text(x + w / 2, y + h / 2, metin, ha="center", va="center", fontsize=fs, color=INK, linespacing=1.15)
    return (x, y, w, h)


def ok(ax, a, b, kesikli=False, kenar=("r", "l")):
    def nokta(k, yer):
        x, y, w, h = k
        return {"r": (x + w + 0.3, y + h / 2), "l": (x - 0.3, y + h / 2), "t": (x + w / 2, y + h + 0.3),
                "b": (x + w / 2, y - 0.3)}[yer]
    ax.annotate("", xy=nokta(b, kenar[1]), xytext=nokta(a, kenar[0]),
                arrowprops=dict(arrowstyle="-|>", lw=0.6, color=INK2, mutation_scale=6,
                                ls=(0, (3, 2)) if kesikli else "-", shrinkA=0, shrinkB=0))


def main():
    stil()
    s = json.load(open(SONUC / "sayilar.json"))
    n_abd = pd.read_csv(SONUC / "dis_bolge_gol.csv").iloc[:, 0].nunique()
    donem = f"{s['hc_ilk'][:7]} – {s['hc_son'][:7]}"
    fig, ax = plt.subplots(figsize=(TAM, 92 * MM))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 60)
    ax.axis("off")

    # sütun başlıkları
    for x, t in [(9, "Inputs"), (36.5, "Ensemble components"), (60.5, "Ensemble"), (86, "Outputs")]:
        ax.text(x, 58.6, t, ha="center", va="center", fontsize=6.4, color=INK, weight="bold")

    g_swot = kutu(ax, 1, 46, 16, 9, f"SWOT LakeSP (Hydrocron)\n{s['pld_hazne_sayisi']} reservoirs, "
                  f"{s['sekil1_toplam_gozlem']:,} obs.\n{donem}", "girdi")
    g_pld = kutu(ax, 1, 34.5, 16, 8, f"Prior Lake Database\n{s['pld_surum']} ({s['pld_kimlik_sayisi']} lake IDs)",
                 "girdi")
    g_opt = kutu(ax, 1, 23, 16, 8, "Sentinel-2 MNDWI /\nDynamic World area", "girdi")
    g_atl = kutu(ax, 1, 11.5, 16, 8, "ICESat-2 ATL13 v007\n(independent WSE)", "girdi")
    g_usgs = kutu(ax, 1, 0.5, 16, 8, f"USGS gauges\n{n_abd} U.S. lakes", "girdi")

    b_s = kutu(ax, 25, 43, 23, 12, "S  Quality filter (4)\nS0 official q = 0\nS1 q ≤ 1 + 5·MAD\nS2* q0 + q1 at 10–60 km cross-track\n"
               "S3 HALF (adjusted WSE)", "bilesen", fs=5.3, kalin=True)
    b_h = kutu(ax, 25, 28.5, 23, 10, "H  Hypsometry A(h) (2)\nH0 SWOT area\nH1 optical area", "bilesen", kalin=True)
    b_v = kutu(ax, 25, 14, 23, 10, "V  Vertical alignment (2)\nV0 none\nV1 ATL13 offset per chain", "bilesen",
               kalin=True)

    t_16 = kutu(ax, 53, 27, 15, 14, "4 × 2 × 2 =\n16 members\n\nmonthly ΔS per\nreservoir", "topluluk", fs=6,
                kalin=True)

    c6 = kutu(ax, 75, 47, 22, 8, "Variance shares S / H / V\n(factorial ANOVA) — Fig. 6", "cikti")
    c5 = kutu(ax, 75, 36, 22, 8, "Reservoir ΔS series,\nP5–P95 band — Fig. 5", "cikti")
    c7 = kutu(ax, 75, 25, 22, 8, "Country / basin annual ΔS\nand H3 (2025 − 2024) — Fig. 7", "cikti")
    c8 = kutu(ax, 75, 14, 22, 8, f"Multiverse: {s['sekil8_sartname_sayisi']} specifications\n"
              "× 16 members — Fig. 8", "cikti")

    d3 = kutu(ax, 25, 0.5, 23, 8, "Out-of-region test of S\n(gauge ↔ SWOT) — Fig. 3", "dogrulama", kesikli=True)
    d4 = kutu(ax, 53, 0.5, 22, 8, f"Independent check of S\n({s['sekil4_atl13_eslesme']} ATL13 matches) — Fig. 4",
              "dogrulama", kesikli=True)

    ok(ax, g_swot, b_s)
    ok(ax, g_pld, b_s)
    ok(ax, g_pld, b_h)
    ok(ax, g_opt, b_h)
    ok(ax, g_atl, b_v)
    ok(ax, g_usgs, d3, kesikli=True)
    ok(ax, g_atl, d4, kesikli=True, kenar=("r", "t"))
    for b in (b_s, b_h, b_v):
        ok(ax, b, t_16)
    for c in (c6, c5, c7, c8):
        ok(ax, t_16, c)

    ax.text(87, 4.5, "dashed = validation arm\n(not part of the ensemble)", ha="center", va="center", fontsize=5,
            color=INK2, style="italic")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    kaydet(fig, "Fig2", SEKIL)

    s.update({"sekil2_uye_sayisi": 16, "sekil2_abd_gol": int(n_abd), "sekil2_donem": donem})
    json.dump(s, open(SONUC / "sayilar.json", "w"), ensure_ascii=False, indent=1)
    print({k: v for k, v in s.items() if k.startswith("sekil2_")})


if __name__ == "__main__":
    main()
