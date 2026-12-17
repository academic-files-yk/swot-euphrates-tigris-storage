"""KEŞİF (ön kayıt dışı) — M001 09_topluluk: S payı neden ~1? Tek üye mi, tek ay mı?
1) Hazne başına S üyelerinin ΔS'si topluluk ortalamasından ne kadar sapıyor (medyan |sapma|, hm³).
2) Bir S üyesi çıkarılınca (3×2×2) havza/hazne S payı.
3) SS_toplam'ın en büyük ayının payı (tek ay baskınlığı).
Girdi: 04_sonuc/topluluk_dS.csv (K0 ve K8). Keşif (ön kayıtta yok): her S üyesi çıkarılınca S payı; hazne başına üyelerin topluluk ortalamasından sapması."""
from pathlib import Path

import numpy as np
import pandas as pd

M = Path(__file__).resolve().parents[1] / "04_sonuc"
S_UYE = ["S0", "S1", "S2", "S3"]
d = pd.read_csv(M / "topluluk_dS.csv")
pd.set_option("display.width", 220)


def s_payi(p, s_list):
    x = p[[(a, b, c) for a in s_list for b in ["H0", "H1"] for c in ["V0", "V1"]]].dropna().to_numpy()
    x = x.reshape(len(x), len(s_list), 2, 2)
    m = x.mean(axis=(1, 2, 3), keepdims=True)
    ms = x.mean(axis=(2, 3), keepdims=True)
    top = ((x - m) ** 2).sum(axis=(1, 2, 3))
    S = 4 * ((ms - m) ** 2).sum(axis=(1, 2, 3))
    return S.sum() / top.sum(), (top.max() / top.sum()) if top.sum() > 0 else np.nan, len(x)


for kural in ["K0", "K8"]:
    print(f"\n=== {kural} ===")
    dk = d[d["kural"] == kural]
    satir = []
    for hz, g in dk.groupby("hazne"):
        p = g.pivot_table(index="ay", columns=["S", "H", "V"], values="dS_hm3")
        if not all((a, b, c) in p.columns for a in S_UYE for b in ["H0", "H1"] for c in ["V0", "V1"]):
            satir.append({"hazne": hz, "not": "S üyesi eksik (" + ",".join(sorted(set(g["S"]))) + ")"})
            continue
        pt = p[[(a, b, c) for a in S_UYE for b in ["H0", "H1"] for c in ["V0", "V1"]]].dropna()
        ort = pt.mean(axis=1)
        r = {"hazne": hz, "n_ay": len(pt)}
        for u in S_UYE:
            r[f"sapma_{u}"] = round(float((pt.xs(u, axis=1, level="S").mean(axis=1) - ort).abs().median()), 1)
        tam, enbuyuk_ay, _ = s_payi(p, S_UYE)
        r["S_payi"], r["en_buyuk_ay_payi"] = round(tam, 3), round(enbuyuk_ay, 3)
        for u in S_UYE:
            r[f"S_payi_{u}siz"] = round(s_payi(p, [x for x in S_UYE if x != u])[0], 3)
        satir.append(r)
    print(pd.DataFrame(satir).to_string(index=False))
