"""M001: varyans payları ayların kareler toplamından birikir; tek uç ayın etkisi var mı?
Her birim (Havza, TR, SY, IQ) ve kural (K0, K8) için: ay ay S payı (SS_S / SS_toplam) medyanı ve %25–75'i,
en büyük toplam SS'li ayın toplamdaki payı ve o ay çıkarılınca S payı. 09_topluluk.py ile aynı ss() tanımı; 'ortak' = 16 üyenin hepsi.
Çıktı: 04_sonuc/aylik_pay_dagilim.csv, sayilar.json["aylik_pay_dagilim"]"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
K = Path(__file__).resolve().parents[1]; SON = K / "04_sonuc"
S_UYE, H_UYE, V_UYE = ["S0", "S1", "S2", "S3"], ["H0", "H1"], ["V0", "V1"]
def ss(x):
    m = x.mean(axis=(1, 2, 3), keepdims=True); a, b, c = x.shape[1:]
    ms = x.mean(axis=(2, 3), keepdims=True)
    top = ((x - m) ** 2).sum(axis=(1, 2, 3)); S = b * c * ((ms - m) ** 2).sum(axis=(1, 2, 3))
    return S, top
d = pd.read_csv(SON / "topluluk_dS.csv")
n = d.groupby(["kural", "hazne", "ay"])["dS_hm3"].transform("count")
d = d[n == 16]
out = []
for kural, g0 in d.groupby("kural"):
    for birim, g in [("Havza", g0)] + [(u, g0[g0.ulke == u]) for u in ["TR", "SY", "IQ"]]:
        t = g.groupby(["ay", "S", "H", "V"], as_index=False)["dS_hm3"].sum()
        aylar = sorted(t.ay.unique())
        x = np.stack([t[t.ay == a].set_index(["S", "H", "V"]).reindex(pd.MultiIndex.from_product([S_UYE, H_UYE, V_UYE]))["dS_hm3"].to_numpy().reshape(4, 2, 2) for a in aylar])
        S, top = ss(x)
        pay_ay = S / np.where(top > 0, top, np.nan)
        j = int(np.nanargmax(top)); maske = np.arange(len(top)) != j
        out.append({"kural": kural, "birim": birim, "n_ay": len(aylar), "S_pay_toplam": S.sum() / top.sum(),
                    "S_pay_ay_medyan": float(np.nanmedian(pay_ay)), "S_pay_ay_p25": float(np.nanpercentile(pay_ay, 25)),
                    "S_pay_ay_p75": float(np.nanpercentile(pay_ay, 75)), "en_buyuk_ay": aylar[j],
                    "en_buyuk_ay_SS_payi": float(top[j] / top.sum()), "S_pay_o_ay_haric": float(S[maske].sum() / top[maske].sum())})
o = pd.DataFrame(out); o.to_csv(SON / "aylik_pay_dagilim.csv", index=False)
say = json.load(open(SON / "sayilar.json")); say["aylik_pay_dagilim"] = o.round(4).to_dict(orient="records")
json.dump(say, open(SON / "sayilar.json", "w"), ensure_ascii=False, indent=1)
print(o.round(3).to_string())
