"""M001 — 07_hizalama.py: ön kayıt §4.1 V bileşeni, V1 (ICESat-2 ATL13 v007'ye ofset).

Girdi : 04_sonuc/suzgec_gozlem.csv (S0–S3 üyelikleri), 04_sonuc/pld_hazne.csv,
        veri_dis/atl13_swot_matchups_pld203.json (PLD v203 poligonu içinde ± 1 gün SWOT ↔ ATL13).
Çıktı : 04_sonuc/hizalama_ofset.csv (S × hazne × zincir: n, ofset, MAD, kaynak),
        04_sonuc/hizalama_wse.csv (gözlem başına wse_V1_<S>), sayilar.json["hizalama"].
Zincir: crid PGD0 | PID0 ∪ PID2 (PLD v202/v203 geometrisi aynı). Zaman: UTC.
Geçiş etkisi (Δ = ofset_PID − ofset_PGD) × PLD ref_area yalnız büyüklük kestirimidir (keşif);
V'nin ΔS'ye gerçek etkisi topluluk betiğinde (08) H eğrisiyle hesaplanır."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parents[1]
SONUC = KOK / "04_sonuc"
ATL13 = KOK / "veri_dis" / "atl13_swot_matchups_pld203.json"
UYELER = ["S0", "S1", "S1k3", "S2", "S3"]
N_MIN = 3

s = pd.read_csv(SONUC / "suzgec_gozlem.csv")
s["zincir"] = np.where(s["crid"] == "PGD0", "PGD", "PID")
s["anahtar"] = s["time_str"].str[:19]
pld = pd.read_csv(SONUC / "pld_hazne.csv").set_index("hazne")

e = pd.DataFrame([dict(r, hazne=hz) for hz, rs in json.loads(ATL13.read_text())["eslesme"].items() for r in rs])
e["anahtar"] = e["swot_zaman"].str[:19]
_es = pd.read_csv(SONUC / "tisrin_zaman_esleme.csv").set_index("diger_zaman")["tutulan_zaman"]  # Tişrin birleşik kayıt
e["anahtar"] = e["anahtar"].map(_es).fillna(e["anahtar"])
# Tişrin iki PLD kimliği aynı WSE'yi döndürür → zaman başına tek gözlem
g = s.drop_duplicates(["hazne", "anahtar"])
m = e.merge(g, on=["hazne", "anahtar"], how="left", validate="many_to_one")
print("eşleşme", len(e), "| suzgec_gozlem'de bulunan", int(m["crid"].notna().sum()))
m = m[m["crid"].notna()]

satir = []
for u in UYELER:
    wse = "wse_adj_S3" if u == "S3" else "wse"
    mu = m[m[u].astype(bool)].copy()
    mu["fark"] = mu[wse] - mu["atl13_medyan_iyi"]
    for hz in pld.index:
        mh = mu[mu["hazne"] == hz]
        genel = mh["fark"].median() if len(mh) >= N_MIN else np.nan
        for z in ["PGD", "PID"]:
            f = mh.loc[mh["zincir"] == z, "fark"]
            if len(f) >= N_MIN:
                of, kay = f.median(), "zincir"
            elif not np.isnan(genel):
                of, kay = genel, "hazne"
            else:
                of, kay = 0.0, "yok"
            mad = float((f - f.median()).abs().median()) if len(f) else np.nan
            satir.append({"uye": u, "hazne": hz, "ulke": pld.loc[hz, "ulke"], "zincir": z, "n": len(f),
                          "ofset_m": round(float(of), 3), "mad_m": round(mad, 3) if len(f) else np.nan, "kaynak": kay})
of = pd.DataFrame(satir)
of.to_csv(SONUC / "hizalama_ofset.csv", index=False)

# gözlem başına hizalanmış WSE
w = s[["hazne", "lake_id", "time_str", "crid", "zincir"] + UYELER].copy()
for u in UYELER:
    o = of[of["uye"] == u].set_index(["hazne", "zincir"])["ofset_m"]
    taban = s["wse_adj_S3"] if u == "S3" else s["wse"]
    w[f"wse_V1_{u}"] = np.where(s[u].astype(bool), taban - o.reindex(list(zip(s["hazne"], s["zincir"]))).to_numpy(), np.nan)
w.to_csv(SONUC / "hizalama_wse.csv", index=False)

# zincir geçişindeki ofset sıçraması ve kaba hacim karşılığı (keşif)
p = of.pivot_table(index=["uye", "hazne", "ulke"], columns="zincir", values=["ofset_m", "kaynak"], aggfunc="first")
gec = pd.DataFrame({"PGD": p[("ofset_m", "PGD")], "PID": p[("ofset_m", "PID")],
                    "iki_zincir_kendi": (p[("kaynak", "PGD")] == "zincir") & (p[("kaynak", "PID")] == "zincir")}).reset_index()
gec["sicrama_m"] = (gec["PID"] - gec["PGD"]).round(3)
gec["hacim_hm3"] = (gec["sicrama_m"] * gec["hazne"].map(pld["ref_area_km2"])).round(1)
print(of.pivot_table(index="hazne", columns=["uye", "zincir"], values="ofset_m").round(2).to_string())
print(gec[gec["iki_zincir_kendi"]].to_string(index=False))

sj = json.loads((SONUC / "sayilar.json").read_text())
sj["hizalama"] = {
    "kural": "00_TASARIM §9 2026-12-06 08:13", "atl13_eslesme": int(len(e)), "eslesen_gozlem": int(len(m)),
    "kaynak_sayisi": {u: of[of["uye"] == u]["kaynak"].value_counts().to_dict() for u in UYELER},
    "iki_zincirli_hazne": {u: int(gec[(gec["uye"] == u) & gec["iki_zincir_kendi"]].shape[0]) for u in UYELER},
    "sicrama_m": {f"{r.uye}_{r.hazne}": r.sicrama_m for r in gec[gec["iki_zincir_kendi"]].itertuples()},
    "sicrama_hacim_hm3_kesif": {f"{r.uye}_{r.hazne}": r.hacim_hm3 for r in gec[gec["iki_zincir_kendi"]].itertuples()},
}
(SONUC / "sayilar.json").write_text(json.dumps(sj, ensure_ascii=False, indent=1))
print("07_hizalama tamam")
