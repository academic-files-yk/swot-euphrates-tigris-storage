"""M001 — 04_hipsometri.py: ön kayıt §4.1 H bileşeninin H0 seçeneği (SWOT WSE × SWOT alan) ve §4.4 kapsama eşiği duyarlılığı.

Girdi : 04_sonuc/suzgec_gozlem.csv (S1 bayrağı), 04_sonuc/hydrocron_tam.csv (partial_f, p_ref_area, dark_frac).
Çıktı : 04_sonuc/hipsometri_egri.csv (hazne × kural: n, WSE aralığı, a, b, ρ, durum),
        04_sonuc/hipsometri_dS_aylik.csv (hazne × ay × kural: h_önce, h_sonra, ΔS hm³),
        04_sonuc/hipsometri_ulke.csv (ülke × yıl × kural: ΔS toplamı, katkı veren ay sayısı), sayilar.json["hipsometri"].
Kurallar (ön kayıt günlüğü, 2026-12-04 20:40; sonuçtan önce yazıldı):
  A–h çiftleri yalnız S1 gözlemlerinden.
  K0  partial_f == 0 (ana).  K8/K9  K0 ∪ (partial_f == 1 ∩ area_total/p_ref_area ≥ 0,8 / 0,9).
  Aşırı bağlama: area_total > 1,5 × p_ref_area dışlanır (her kuralda).
  A(h) = a + b·h, Theil–Sen; ≥ 8 çift ve WSE aralığı ≥ 1 m yoksa "kurulamadı".
  ΔS = ∫A(h)dh = a·(h2 − h1) + b/2·(h2² − h1²), ardışık takvim aylarının S1 aylık medyan WSE'si arasında; birim km²·m = hm³.
Zaman: UTC (LakeSP time = 2000-01-01'den saniye)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr, theilslopes

KOK = Path(__file__).resolve().parents[1]
SONUC = KOK / "04_sonuc"
FILL = -999999999999
ULKE = {"Keban": "TR", "Karakaya": "TR", "Ataturk": "TR", "Birecik": "TR", "Ilisu": "TR",
        "Tisrin": "SY", "Tabka_Esad": "SY", "Musul": "IQ", "Haditha": "IQ", "Tharthar": "IQ"}
EN_AZ_CIFT, EN_AZ_ARALIK = 8, 1.0
ASIRI = 1.5

s = pd.read_csv(SONUC / "suzgec_gozlem.csv", dtype={"lake_id": str, "crid": str})
h = pd.read_csv(SONUC / "hydrocron_birlesik.csv", dtype={"lake_id": str, "crid": str})
h = h[(h["time"] != FILL) & (h["wse"] != FILL)]
ek = h[["hazne", "lake_id", "time", "crid", "partial_f", "p_ref_area", "dark_frac"]].drop_duplicates(
    subset=["hazne", "lake_id", "time", "crid"])
d = s.merge(ek, on=["hazne", "lake_id", "time", "crid"], how="left", validate="one_to_one")
assert d["partial_f"].notna().all(), "birleştirmede eksik partial_f"
d["datetime"] = pd.to_datetime(d["time"], unit="s", origin=pd.Timestamp("2000-01-01"))
d["ay"] = d["datetime"].dt.to_period("M")
d["oran"] = d["area_total"] / d["p_ref_area"]
s1 = d[d["S1"].astype(bool)].copy()
s1["asiri"] = s1["oran"] > ASIRI

KURAL = {"K0": s1["partial_f"].eq(0),
         "K8": s1["partial_f"].eq(0) | (s1["partial_f"].eq(1) & (s1["oran"] >= 0.8)),
         "K9": s1["partial_f"].eq(0) | (s1["partial_f"].eq(1) & (s1["oran"] >= 0.9))}

aylik_h = s1.groupby(["hazne", "ay"])["wse"].median()
egri, dS = [], []
for k, maske in KURAL.items():
    c = s1[maske & ~s1["asiri"]]
    for hz in ULKE:
        g = c[c["hazne"] == hz]
        satir = {"hazne": hz, "kural": k, "n_s1": int((s1["hazne"] == hz).sum()), "n_cift": len(g),
                 "n_asiri": int((s1["asiri"] & (s1["hazne"] == hz)).sum()),
                 "wse_aralik_m": round(float(g["wse"].max() - g["wse"].min()), 2) if len(g) else 0.0}
        if len(g) < EN_AZ_CIFT or satir["wse_aralik_m"] < EN_AZ_ARALIK:
            satir["durum"] = "kurulamadı"
            egri.append(satir)
            continue
        b, a, b_lo, b_hi = theilslopes(g["area_total"], g["wse"])
        rho = spearmanr(g["wse"], g["area_total"]).statistic
        art = g["area_total"] - (a + b * g["wse"])
        satir |= {"durum": "kuruldu", "a": a, "b_km2_m": round(float(b), 3), "b_lo": round(float(b_lo), 3),
                  "b_hi": round(float(b_hi), 3), "rho": round(float(rho), 3),
                  "artik_mad_yuzde": round(float(1.4826 * art.abs().median() / g["area_total"].median() * 100), 1)}
        egri.append(satir)
        hs = aylik_h.loc[hz]
        for ay in hs.index[1:]:
            if ay - 1 not in hs.index:
                continue
            h1, h2 = hs[ay - 1], hs[ay]
            dS.append({"hazne": hz, "ulke": ULKE[hz], "kural": k, "ay": str(ay), "h_once": h1, "h_sonra": h2,
                       "dS_hm3": a * (h2 - h1) + b / 2 * (h2 ** 2 - h1 ** 2)})
egri = pd.DataFrame(egri)
dS = pd.DataFrame(dS)
egri.to_csv(SONUC / "hipsometri_egri.csv", index=False)
dS.to_csv(SONUC / "hipsometri_dS_aylik.csv", index=False)
print(egri.drop(columns=["a"], errors="ignore").to_string())

dS["yil"] = dS["ay"].str[:4]
ulke = dS.groupby(["kural", "ulke", "yil"]).agg(dS_hm3=("dS_hm3", "sum"), hazne_ay=("dS_hm3", "size"),
                                               hazne=("hazne", "nunique")).reset_index()
ulke.to_csv(SONUC / "hipsometri_ulke.csv", index=False)
print(ulke.round(1).to_string())

sj = json.loads((SONUC / "sayilar.json").read_text())
sj["hipsometri"] = {
    "kural_tarihi": "2026-12-04 20:40", "en_az_cift": EN_AZ_CIFT, "en_az_aralik_m": EN_AZ_ARALIK, "asiri_bag_esik": ASIRI,
    "s1_gozlem": int(len(s1)), "s1_partial0": int(s1["partial_f"].eq(0).sum()), "s1_asiri": int(s1["asiri"].sum()),
    "kurulan": {k: int(((egri["kural"] == k) & (egri["durum"] == "kuruldu")).sum()) for k in KURAL},
    # fiziksel tutarlılık (ön kayıt denetimi): eğim GA alt sınırı > 0, yani alan seviyeyle birlikte artıyor
    "fiziksel_tutarli": {k: sorted(egri.loc[(egri["kural"] == k) & (egri["b_lo"] > 0), "hazne"]) for k in KURAL},
    "hazne": {f"{r.hazne}_{r.kural}": {"n": int(r.n_cift), "durum": r.durum}
              | ({"b": r.b_km2_m, "rho": r.rho, "artik_mad_yuzde": r.artik_mad_yuzde} if r.durum == "kuruldu" else {})
              for r in egri.itertuples()},
    "ulke_yil_hm3": {f"{r.kural}_{r.ulke}_{r.yil}": round(float(r.dS_hm3), 1) for r in ulke.itertuples()}}
(SONUC / "sayilar.json").write_text(json.dumps(sj, ensure_ascii=False, indent=1))
print("04_hipsometri tamam")
