"""M001 — Şekil 6 (ana şekil, H1/H2): hazne × bileşen varyans payı ısı haritası, ana kural K0.
Satırlar: hazneler q0 (S0 gözlem sayısı) azalan sırada, ardından ülke toplamları ve havza. Sütunlar: S, H, V, SH, SV, HV,
kalan (SHV). Renk: log10 pay (yazıyla %); sağda ortak ay sayısı n. Ortak ayı olmayan hazneler (09'da hücre yok) dışarıda.
Girdi: 04_sonuc/topluluk_pay.csv (09_topluluk.py), suzgec_ozet.csv. Çıktı: 05_sekiller/Fig6.*; sayilar.json 'sekil6_*'."""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from cmcrameri import cm
from matplotlib.colors import LogNorm

KOK = Path(__file__).resolve().parents[1]
SONUC, SEKIL = KOK / "04_sonuc", KOK / "05_sekiller"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sekil_kalite import BIR_SUTUN, INK, INK2, MM, TAM, kaydet, stil  # noqa: E402

ETKI = ["S", "H", "V", "SH", "SV", "HV", "kalan"]
ETKI_AD = ["S", "H", "V", "S×H", "S×V", "H×V", "S×H×V"]
ETIKET = {"Keban": "Keban", "Karakaya": "Karakaya", "Ataturk": "Atatürk", "Birecik": "Birecik", "Ilisu": "Ilısu",
          "Tisrin": "Tishrin", "Tabka_Esad": "Tabqa", "Musul": "Mosul", "Haditha": "Haditha", "Tharthar": "Tharthar",
          "TR": "Türkiye", "SY": "Syria", "IQ": "Iraq", "Havza": "Basin"}
ALT = 1e-4


def main():
    stil()
    p = pd.read_csv(SONUC / "topluluk_pay.csv")
    p = p[(p.kural == "K0") & p.etki.isin(ETKI)]
    q0 = pd.read_csv(SONUC / "suzgec_ozet.csv").set_index("hazne")["S0"]
    hazne = [h for h in q0.sort_values(ascending=False).index if h in set(p.birim)]
    eksik = [h for h in q0.index if h not in set(p.birim)]
    satir = hazne + ["TR", "SY", "IQ", "Havza"]
    M = p.pivot(index="birim", columns="etki", values="pay").loc[satir, ETKI]
    n = p.groupby("birim")["n_ay"].first().loc[satir]

    fig, ax = plt.subplots(figsize=(BIR_SUTUN * 1.25, 88 * MM))
    im = ax.imshow(M.clip(lower=ALT).values, cmap=cm.batlow, norm=LogNorm(ALT, 1), aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M.iat[i, j] * 100
            t = "<0.01" if v < 0.01 else (f"{v:.0f}" if v >= 10 else f"{v:.2f}" if v < 1 else f"{v:.1f}")
            ax.text(j, i, t, ha="center", va="center", fontsize=5.6,
                    color="white" if M.iat[i, j] < 0.05 else INK)
    ax.axhline(len(hazne) - 0.5, color="white", lw=2.0)
    ax.set_xticks(range(len(ETKI)))
    ax.set_xticklabels(ETKI_AD)
    ax.set_yticks(range(len(satir)))
    ax.set_yticklabels([f"{ETIKET[s]} ({int(q0[s])})" if s in q0 else ETIKET[s] for s in satir])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.xaxis.tick_top()
    for i, v in enumerate(n):
        ax.text(len(ETKI) - 0.35, i, f"{v}", ha="left", va="center", fontsize=6, color=INK2)
    ax.text(len(ETKI) - 0.35, -0.95, "n", ha="left", va="center", fontsize=6, color=INK2, style="italic")
    cb = fig.colorbar(im, ax=ax, orientation="horizontal", fraction=0.05, pad=0.04, aspect=30)
    cb.set_ticks([1e-4, 1e-3, 1e-2, 1e-1, 1])
    cb.set_ticklabels(["≤0.01", "0.1", "1", "10", "100"])
    cb.set_label("Share of ensemble ΔS variance (%)")
    cb.outline.set_linewidth(0.4)
    fig.subplots_adjust(left=0.27, right=0.90, top=0.93, bottom=0.12)
    kaydet(fig, "Fig6", SEKIL)

    say = json.load(open(SONUC / "sayilar.json"))
    say.update({"sekil6_hazne_sayisi": len(hazne), "sekil6_disarida": ", ".join(ETIKET[h] for h in eksik),
                "sekil6_S_pay_min_hazne": ETIKET[M.loc[hazne, "S"].idxmin()],
                "sekil6_S_pay_min_yuzde": round(float(M.loc[hazne, "S"].min() * 100), 1)})
    json.dump(say, open(SONUC / "sayilar.json", "w"), ensure_ascii=False, indent=1)
    print("Fig6: satır", satir, "dışarıda", eksik)


if __name__ == "__main__":
    main()
