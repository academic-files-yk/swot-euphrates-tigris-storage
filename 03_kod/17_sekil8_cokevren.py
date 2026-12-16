"""M001 — Şekil 8: çok-evren duyarlılığı (H3). Birim (TR, SY, IQ, Havza) × şartname (kural K0/K8 × küme tum/tutarli)
için 16 üyenin her birinin ΔS2025 − ΔS2024 değeri; renk = S, işaret = H (o H0, ^ H1), dolgu = V (dolu V0, boş V1).
Birimdeki hazneler 10_yillik.py ile aynı (yillik_H3.csv 'hazneler'); IQ 'tutarli' kümede hazne yok → boş satır.
Üye toplamları yillik_H3.csv 'd_medyan_hm3' ile sınanır (assert).
Girdi: 04_sonuc/yillik_dS.csv, yillik_H3.csv. Çıktı: 05_sekiller/Fig8.*; 04_sonuc/cokevren_H3.csv; sayilar.json 'sekil8_*'."""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

KOK = Path(__file__).resolve().parents[1]
SONUC, SEKIL = KOK / "04_sonuc", KOK / "05_sekiller"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sekil_kalite import INK, INK2, MM, PALET, TAM, baslik, kaydet, stil  # noqa: E402

BIRIM = ["TR", "SY", "IQ", "Havza"]
BIRIM_AD = {"TR": "Türkiye", "SY": "Syria", "IQ": "Iraq", "Havza": "Basin"}
SART = [("K0", "tum"), ("K0", "tutarli"), ("K8", "tum"), ("K8", "tutarli")]
SART_AD = {("K0", "tum"): "K0 · all", ("K0", "tutarli"): "K0 · consistent",
           ("K8", "tum"): "K8 · all", ("K8", "tutarli"): "K8 · consistent"}
S_RENK = {"S0": PALET[0], "S1": PALET[1], "S2": PALET[2], "S3": PALET[3]}  # Fig3/Fig4 ile aynı
H_IS = {"H0": "o", "H1": "^"}


def main():
    stil()
    y = pd.read_csv(SONUC / "yillik_dS.csv")
    h3 = pd.read_csv(SONUC / "yillik_H3.csv").set_index(["kural", "kume", "birim"])
    satir = []
    for (k, km) in SART:
        for br in BIRIM:
            r = h3.loc[(k, km, br)]
            if not isinstance(r.hazneler, str):
                continue
            hz = r.hazneler.split("+")
            p = y[(y.kural == k) & y.hazne.isin(hz) & y.yil.isin([2024, 2025])].pivot_table(
                index=["S", "H", "V"], columns="yil", values="dS_hm3", aggfunc="sum")
            d = (p[2025] - p[2024]) / 1000
            assert len(d) == 16 and abs(d.median() * 1000 - r.d_medyan_hm3) < 1, (k, km, br)
            for (s, hh, v), val in d.items():
                satir.append(dict(kural=k, kume=km, birim=br, S=s, H=hh, V=v, d_km3=round(float(val), 3)))
    c = pd.DataFrame(satir)
    c.to_csv(SONUC / "cokevren_H3.csv", index=False)

    fig, ax = plt.subplots(1, 4, figsize=(TAM, 62 * MM), sharey=True)
    rng = np.random.default_rng(8)
    for a, br in zip(ax, BIRIM):
        for i, sp in enumerate(SART):
            v = c[(c.kural == sp[0]) & (c.kume == sp[1]) & (c.birim == br)]
            if v.empty:
                a.text(0.5, i, "no reservoir", ha="center", va="center", fontsize=5.8, color=INK2,
                       style="italic", transform=a.get_yaxis_transform())
                continue
            jit = rng.uniform(-0.22, 0.22, len(v))
            for (_, r), dy in zip(v.iterrows(), jit):
                a.plot(r.d_km3, i + dy, ls="none", marker=H_IS[r.H], ms=3.2, mec=S_RENK[r.S],
                       mfc=S_RENK[r.S] if r.V == "V0" else "white", mew=0.7, alpha=0.9)
            n_neg = int((v.d_km3 < 0).sum())
            a.text(1.0, i, f"{n_neg}/16", fontsize=5.5, color=INK if n_neg in (0, 16) else INK2,
                   fontweight="bold" if n_neg in (0, 16) else "normal", ha="right", va="center",
                   transform=a.get_yaxis_transform())
        a.axvline(0, color=INK2, lw=0.5)
        a.set_xlabel(r"ΔS$_{2025}$ − ΔS$_{2024}$ (km$^3$)", fontsize=6)
        x0, x1 = a.get_xlim()
        a.set_xlim(x0, x1 + 0.28 * (x1 - x0))  # sağda n/16 için yer
        baslik(a, "abcd"[BIRIM.index(br)], BIRIM_AD[br])
    ax[0].set_yticks(range(len(SART)))
    ax[0].set_yticklabels([SART_AD[s] for s in SART], fontsize=6)
    ax[0].set_ylim(len(SART) - 0.5, -0.5)
    el = [Line2D([], [], ls="none", marker="o", ms=3.2, mec=S_RENK[s], mfc=S_RENK[s], label=s.replace("S2", "S2*"))
          for s in S_RENK]
    el += [Line2D([], [], ls="none", marker="o", ms=3.2, mec=INK2, mfc="white", label="H0"),
           Line2D([], [], ls="none", marker="^", ms=3.2, mec=INK2, mfc="white", label="H1"),
           Line2D([], [], ls="none", marker="s", ms=3.2, mec=INK2, mfc=INK2, label="V0 (filled)"),
           Line2D([], [], ls="none", marker="s", ms=3.2, mec=INK2, mfc="white", label="V1 (open)")]
    fig.legend(handles=el, loc="lower center", ncol=8, fontsize=5.8, frameon=False, bbox_to_anchor=(0.5, 0.0),
               handletextpad=0.2, columnspacing=1.0)
    fig.subplots_adjust(left=0.13, right=0.98, top=0.88, bottom=0.27, wspace=0.12)
    kaydet(fig, "Fig8", SEKIL)

    oz = (c.groupby(["kural", "kume", "birim"])["d_km3"]
          .agg(medyan="median", n_negatif=lambda s: int((s < 0).sum())).reset_index())
    say = json.load(open(SONUC / "sayilar.json"))
    say.update({
        "sekil8_sartname_sayisi": len(SART),
        "sekil8_isaret_saglam_her_sartname": [BIRIM_AD[b] for b in BIRIM
                                              if set(oz[oz.birim == b].n_negatif) <= {0, 16}
                                              and len(oz[oz.birim == b]) == len(SART)],
        "sekil8_ozet": {f"{r.birim}_{r.kural}_{r.kume}": [round(float(r.medyan), 2), int(r.n_negatif)]
                        for r in oz.itertuples()},
    })
    json.dump(say, open(SONUC / "sayilar.json", "w"), ensure_ascii=False, indent=1)
    print(oz.round(2).to_string())
    print("işaret her şartnamede sağlam:", say["sekil8_isaret_saglam_her_sartname"])


if __name__ == "__main__":
    main()
