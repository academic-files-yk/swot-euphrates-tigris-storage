"""M001 — 06_hipsometri_h1.py: ön kayıt §4.1 H1 (SWOT WSE × Sentinel-2 MNDWI alanı) ve H1-DW duyarlılığı (Dynamic World).

Girdi : 04_sonuc/suzgec_gozlem.csv (S1), 04_sonuc/optik/*.csv (05_optik_alan.py önbelleği).
Çıktı : 04_sonuc/hipsometri_h1_cift.csv (S1 gözlemi ↔ en yakın geçerli optik gün), hipsometri_h1_egri.csv,
        hipsometri_h1_dS_aylik.csv, hipsometri_h1_ulke.csv, sayilar.json["hipsometri_h1"].
Kurallar: geçerli gün = gecerli_km2 / aoi_km2 ≥ 0,95 (DW için dw_gecerli_km2 / aoi_km2 ≥ 0,95); eşleşme ± 5 gün, eşitlikte önceki gün;
A(h) = a + b·h Theil–Sen; ≥ 8 çift ve WSE aralığı ≥ 1 m; ΔS = a·(h2 − h1) + b/2·(h2² − h1²) (hm³); fiziksel tutarlılık b_lo > 0.
Önbellek eksikse (05 bitmemişse) yalnız mevcut parçalarla çalışır ve sayilar.json'a "tam": false yazar. Zaman: UTC."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr, theilslopes

KOK = Path(__file__).resolve().parents[1]
SONUC = KOK / "04_sonuc"
ULKE = {"Keban": "TR", "Karakaya": "TR", "Ataturk": "TR", "Birecik": "TR", "Ilisu": "TR",
        "Tisrin": "SY", "Tabka_Esad": "SY", "Musul": "IQ", "Haditha": "IQ", "Tharthar": "IQ"}
EN_AZ_CIFT, EN_AZ_ARALIK, GECERLI, PENCERE = 8, 1.0, 0.95, 5
BEKLENEN_PARCA = 60  # 10 hazne × 6 yarıyıl

parca = sorted((SONUC / "optik").glob("*.csv"))
o = pd.concat([pd.read_csv(p) for p in parca], ignore_index=True)
o["gun"] = pd.to_datetime(o["gun"])
s = pd.read_csv(SONUC / "suzgec_gozlem.csv", dtype={"lake_id": str, "crid": str})
s1 = s[s["S1"].astype(bool)].copy()
s1["datetime"] = pd.to_datetime(s1["time"], unit="s", origin=pd.Timestamp("2000-01-01"))
s1["gun"] = s1["datetime"].dt.normalize()
s1["ay"] = s1["datetime"].dt.to_period("M")

YONTEM = {"H1": ("mndwi_km2", o["gecerli_km2"] / o["aoi_km2"] >= GECERLI),
          "H1DW": ("dw_su_km2", o["dw_gecerli_km2"] / o["aoi_km2"] >= GECERLI)}
cift = []
for y, (sut, maske) in YONTEM.items():
    gec = o[maske]
    for hz, g in s1.groupby("hazne"):
        og = gec[gec["hazne"] == hz].sort_values("gun")
        if og.empty:
            continue
        gunler = og["gun"].to_numpy()
        for r in g.itertuples():
            fark = (gunler - np.datetime64(r.gun)) / np.timedelta64(1, "D")
            mutlak = np.abs(fark)
            en = mutlak.min()
            if en > PENCERE:
                continue
            i = np.flatnonzero(mutlak == en)[0]  # sıralı dizide eşitlikte önceki gün önce gelir
            cift.append({"yontem": y, "hazne": hz, "time": r.time, "gun_swot": r.gun.date(), "gun_optik": og.iloc[i]["gun"].date(),
                         "fark_gun": int(fark[i]), "wse": r.wse, "alan_km2": og.iloc[i][sut]})
cift = pd.DataFrame(cift)
cift.to_csv(SONUC / "hipsometri_h1_cift.csv", index=False)

aylik_h = s1.groupby(["hazne", "ay"])["wse"].median()
egri, dS = [], []
for y in YONTEM:
    c = cift[cift["yontem"] == y]
    for hz in ULKE:
        g = c[c["hazne"] == hz]
        satir = {"hazne": hz, "yontem": y, "n_cift": len(g),
                 "wse_aralik_m": round(float(g["wse"].max() - g["wse"].min()), 2) if len(g) else 0.0}
        if len(g) < EN_AZ_CIFT or satir["wse_aralik_m"] < EN_AZ_ARALIK:
            egri.append(satir | {"durum": "kurulamadı"})
            continue
        b, a, b_lo, b_hi = theilslopes(g["alan_km2"], g["wse"])
        art = g["alan_km2"] - (a + b * g["wse"])
        satir |= {"durum": "kuruldu", "a": a, "b_km2_m": round(float(b), 3), "b_lo": round(float(b_lo), 3),
                  "b_hi": round(float(b_hi), 3), "rho": round(float(spearmanr(g["wse"], g["alan_km2"]).statistic), 3),
                  "artik_mad_yuzde": round(float(1.4826 * art.abs().median() / g["alan_km2"].median() * 100), 1)}
        egri.append(satir)
        hs = aylik_h.loc[hz]
        for ay in hs.index[1:]:
            if ay - 1 in hs.index:
                h1, h2 = hs[ay - 1], hs[ay]
                dS.append({"hazne": hz, "ulke": ULKE[hz], "yontem": y, "ay": str(ay), "h_once": h1, "h_sonra": h2,
                           "dS_hm3": a * (h2 - h1) + b / 2 * (h2 ** 2 - h1 ** 2)})
egri = pd.DataFrame(egri)
dS = pd.DataFrame(dS, columns=["hazne", "ulke", "yontem", "ay", "h_once", "h_sonra", "dS_hm3"])
egri.to_csv(SONUC / "hipsometri_h1_egri.csv", index=False)
dS.to_csv(SONUC / "hipsometri_h1_dS_aylik.csv", index=False)
print(egri.drop(columns=["a"], errors="ignore").to_string())

dS["yil"] = dS["ay"].str[:4]
ulke = dS.groupby(["yontem", "ulke", "yil"]).agg(dS_hm3=("dS_hm3", "sum"), hazne_ay=("dS_hm3", "size"),
                                                hazne=("hazne", "nunique")).reset_index()
ulke.to_csv(SONUC / "hipsometri_h1_ulke.csv", index=False)
print(ulke.round(1).to_string())

gecerli_gun = {y: int(m.sum()) for y, (_, m) in YONTEM.items()}
sj = json.loads((SONUC / "sayilar.json").read_text())
sj["hipsometri_h1"] = {
    "kural_tarihi": "2026-12-05 08:27", "tam": len(parca) == BEKLENEN_PARCA, "parca": len(parca),
    "optik_gun": int(len(o)), "gecerli_gun": gecerli_gun,
    "cift": {y: int((cift["yontem"] == y).sum()) for y in YONTEM},
    "kurulan": {y: int(((egri["yontem"] == y) & (egri["durum"] == "kuruldu")).sum()) for y in YONTEM},
    "fiziksel_tutarli": {y: sorted(egri.loc[(egri["yontem"] == y) & (egri.get("b_lo", pd.Series(np.nan, index=egri.index)) > 0), "hazne"])
                         for y in YONTEM},
    "hazne": {f"{r.hazne}_{r.yontem}": {"n": int(r.n_cift), "durum": r.durum}
              | ({"b": r.b_km2_m, "rho": r.rho, "artik_mad_yuzde": r.artik_mad_yuzde} if r.durum == "kuruldu" else {})
              for r in egri.itertuples()},
    "ulke_yil_hm3": {f"{r.yontem}_{r.ulke}_{r.yil}": round(float(r.dS_hm3), 1) for r in ulke.itertuples()}}
(SONUC / "sayilar.json").write_text(json.dumps(sj, ensure_ascii=False, indent=1))
print("06_hipsometri_h1 tamam", "(tam)" if sj["hipsometri_h1"]["tam"] else f"(kısmi: {len(parca)}/{BEKLENEN_PARCA} parça)")
