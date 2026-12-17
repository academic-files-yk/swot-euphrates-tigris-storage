"""M001 — 03_suzgec.py: ön kayıt §4.1 S bileşeni (S0–S3) ve §4.4 MAD duyarlılığı; B5 keşfi (işleme zinciri/crid kırılması).

Girdi : Hydrocron LakeSP_D PriorLake serisi, HALF'ın istediği alanlarla (04_sonuc/hydrocron_tam.csv; yoksa indirilir, --yenile ile yeniden).
Çıktı : 04_sonuc/suzgec_gozlem.csv (hazne × gözlem × S0/S1/S1k3/S2/S3 bayrakları, S3 için wse_adjusted),
        04_sonuc/suzgec_ozet.csv, 04_sonuc/crid_kirilma.csv, sayilar.json["suzgec"].
Süzgeçler (ön kayıt §4.1):
  S0  quality_f == 0 (resmî).
  S1  quality_f ∈ {0,1} + hazne başına |wse − medyan| ≤ k·1,4826·MAD, k = 5 (S1k3: k = 3, §4.4 duyarlılığı).
  S2  SQRTL (doi:10.3390/rs18101609): quality_f == 0 ∪ (quality_f == 1 ∩ kesme mesafesi sınırlı). Nominal KaRIn şeridi
      10 km ≤ |xtrk_dist| ≤ 60 km alındı → "S2*"; yayımlanmış 8,1–58,1 km penceresi 23_s2_duyarlilik.sh ile sınanır.
  S3  HALF v1 (Trudel vd. 2026, açık kod doi:10.5281/zenodo.20779362; GitHub LARIC-jw/HALF commit cb0047e, MIT;
      _dis/half_v1_functions.py değiştirilmeden): yazarların half_v1_run.py varsayılanlarıyla strict → lenient → Tukey hiyerarşisi
      + geçişler arası (intra-cycle) düzeltme. HALF sınıflandırıcısı LakeSP'nin hem C hem D sürümünün kalite değişkenleriyle eğitildi (Trudel vd. 2026).
Tekrar eden kayıtlar: Hydrocron aynı geçişi birden çok crid (yeniden işleme) ile döndürebilir. Ana seri her (hazne, time)
için ilk kaydı tutar (HALF'ın kendi kuralı: drop_duplicates('time')); crid farkları ayrıca crid_kirilma.csv'de (KEŞİF).
Tişrin iki PLD nesnesi geçiş başına tisrin_birlestir() ile tek kayda indirilir (04_sonuc/hydrocron_birlesik.csv).
Zaman: UTC (LakeSP time = 2000-01-01'den saniye)."""
import io
import json
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import requests

warnings.filterwarnings("ignore")
KOK = Path(__file__).resolve().parents[1]
SONUC = KOK / "04_sonuc"
sys.path.insert(0, str(Path(__file__).resolve().parent / "_dis"))
import half_v1_functions as half  # noqa: E402

TOHUM = 42
np.random.seed(TOHUM)
FILL = -999999999999
KIMLIK = {"Keban": ["2940021143"], "Karakaya": ["2940021393"], "Ataturk": ["2940021203"], "Ilisu": ["2940021893"],
          "Birecik": ["2940009473"], "Tisrin": ["2940021293", "2940021223"], "Tabka_Esad": ["2940021383"],
          "Musul": ["2940020983"], "Haditha": ["2940021003"], "Tharthar": ["2940004193"]}
ALAN = ("lake_id,time,time_str,wse,wse_u,wse_std,area_total,area_tot_u,xtrk_dist,quality_f,partial_f,dark_frac,xovr_cal_q,"
        "ice_clim_f,ice_dyn_f,cycle_id,pass_id,crid,PLD_version,collection_shortname,p_ref_area")
URL = "https://soto.podaac.earthdatacloud.nasa.gov/hydrocron/v1/timeseries"
BAS, SON = "2023-07-01T00:00:00Z", "2026-11-30T23:59:59Z"
XTRK_S2 = (10_000, 60_000)


def indir():
    parca = []
    for hz, idler in KIMLIK.items():
        for lid in idler:
            r = requests.get(URL, timeout=180, params={
                "feature": "PriorLake", "feature_id": lid, "start_time": BAS, "end_time": SON, "output": "csv",
                "fields": ALAN, "collection_name": "SWOT_L2_HR_LakeSP_D"})
            r.raise_for_status()
            d = pd.read_csv(io.StringIO(r.json()["results"]["csv"]), dtype={"lake_id": str, "crid": str})
            d.insert(0, "hazne", hz)
            parca.append(d)
            print(f"  {hz} {lid}: {len(d)} kayıt", flush=True)
    t = pd.concat(parca, ignore_index=True)
    t.to_csv(SONUC / "hydrocron_tam.csv", index=False)
    return t


ham = (indir() if "--yenile" in sys.argv or not (SONUC / "hydrocron_tam.csv").exists()
       else pd.read_csv(SONUC / "hydrocron_tam.csv", dtype={"lake_id": str, "crid": str}))
print("şema:", list(ham.columns))


def tisrin_birlestir(h, kural="buyuk"):
    """Tişrin iki PLD nesnesi (2940021293, 2940021223) aynı geçişte 3–4 sn arayla ayrı kayıt verir (WSE farkı medyan 2,8 cm).
    Geçiş başına tek kayıt. kural="buyuk" (ana): quality_f = büyük nesnenin (alanın ~%60'ı) bayrağı;
    WSE yalnız bayrağı bu bayrağa eşit ya da daha iyi parçalardan alan ağırlıklı; alan ve p_ref_area tüm geçerli parçaların
    toplamı; bir parça geçersiz/kısmiyse partial_f = 1; zaman damgası ve kimlik büyük nesneden. kural="kotu" (duyarlılık):
    quality_f = parçaların en kötüsü, WSE tüm geçerli parçalardan."""
    T, D = h[h["hazne"] == "Tisrin"].copy(), h[h["hazne"] != "Tisrin"]
    BUYUK = "2940021293"
    sat, es = [], []
    for _, g in T.groupby(["cycle_id", "pass_id"], sort=False):
        ok = g[(g["wse"] != FILL) & g["wse"].notna()]
        if ok.empty:
            sat.append(g.iloc[0]); continue
        a = ok["area_total"].where(ok["area_total"] != FILL).fillna(0).clip(lower=0)
        taban = (ok[ok["lake_id"].astype(str) == BUYUK].iloc[0] if (ok["lake_id"].astype(str) == BUYUK).any() else ok.loc[a.idxmax()]).copy()
        if kural == "buyuk":
            f = taban["quality_f"]; sec = ok[ok["quality_f"] <= f]
        else:
            f = ok["quality_f"].max(); sec = ok
        aw = a.loc[sec.index]; w = aw / aw.sum() if aw.sum() > 0 else pd.Series(1 / len(sec), index=sec.index)
        taban["wse"] = float((sec["wse"] * w).sum())
        taban["quality_f"] = f
        taban["area_total"] = float(a.sum())
        taban["p_ref_area"] = float(g["p_ref_area"].where(g["p_ref_area"] != FILL).drop_duplicates().sum())
        taban["dark_frac"] = float((ok["dark_frac"].where(ok["dark_frac"] != FILL).fillna(0) * (a / a.sum() if a.sum() > 0 else 1 / len(ok))).sum())
        for c in ("xovr_cal_q", "wse_u", "wse_std"):
            taban[c] = sec[c].where(sec[c] != FILL).max()
        taban["partial_f"] = 1 if (len(ok) < g["lake_id"].nunique() or (ok["partial_f"] == 1).any()) else 0
        sat.append(taban)
        for k in g["time_str"].str[:19]:
            es.append({"diger_zaman": k, "tutulan_zaman": taban["time_str"][:19]})
    pd.DataFrame(es).drop_duplicates("diger_zaman").to_csv(SONUC / "tisrin_zaman_esleme.csv", index=False)
    return pd.concat([D, pd.DataFrame(sat)], ignore_index=True)


ham = tisrin_birlestir(ham, kural=os.environ.get("M001_TISRIN_KURAL", "buyuk"))
ham.to_csv(SONUC / "hydrocron_birlesik.csv", index=False)
d = ham[(ham["time"] != FILL) & (ham["wse"] != FILL) & ham["time"].notna() & ham["wse"].notna()].copy()
for c in ("wse_u", "wse_std", "xtrk_dist"):
    d[c] = d[c].mask(d[c] == FILL, np.nan)
d["datetime"] = pd.to_datetime(d["time"], unit="s", origin=pd.Timestamp("2000-01-01"))
d = d.sort_values(["hazne", "time"], kind="mergesort")
n_gecerli = len(d)

# --- B5 KEŞİF: aynı geçişin farklı crid sürümleri (yeniden işleme) arasındaki WSE farkı ---
d["crid_son2"] = d["crid"].astype(str).str[-2:]
kir = []
for (hz, cyc, ps), g in d.groupby(["hazne", "cycle_id", "pass_id"]):
    if g["crid"].nunique() > 1:
        w = g.groupby("crid")["wse"].median()
        kir.append({"hazne": hz, "cycle_id": cyc, "pass_id": ps, "cridler": "|".join(w.index),
                    "wse_aralik_m": round(float(w.max() - w.min()), 3), "q": "|".join(map(str, g["quality_f"]))})
kir = pd.DataFrame(kir)
kir.to_csv(SONUC / "crid_kirilma.csv", index=False)

d = d.drop_duplicates(subset=["hazne", "time"], keep="first").copy()
d["index_col"] = range(len(d))

# --- S0, S1, S1k3, S2* ---
d["S0"] = d["quality_f"] == 0
q01 = d["quality_f"].isin([0, 1])
for ad, k in (("S1", 5), ("S1k3", 3)):
    d[ad] = False
    for hz, g in d[q01].groupby("hazne"):
        med = g["wse"].median()
        mad = (g["wse"] - med).abs().median() or 1e-6
        d.loc[g.index, ad] = (g["wse"] - med).abs() <= k * 1.4826 * mad
ax = d["xtrk_dist"].abs()
d["S2"] = d["S0"] | ((d["quality_f"] == 1) & ax.between(*XTRK_S2))

# --- S3 HALF (half_v1_run.py Adım 1–3, yazar varsayılanları) ---
yeni = '(crid.str.endswith("C2") | crid.str.match(".*D.$"))'
muhafazakar = f'((xovr_cal_q < 1) & ((quality_f < 1) | ((quality_f == 1) & {yeni})))'
kural = ["ice-free", "ice-free", "not apply"]
ortak_ayar = dict(rules_for_ice_free_data=kural, rules_for_ice_covered_data=kural, gauge_df=None, plot_period=[BAS, SON],
                  apply_low_pass_filter="yes", evaluating_at_full_data="no", r2_filter="yes", filter_type="savgol",
                  z_score_thresholds=[2.576, 3.5], maximum_residual_spreads=[0.07, 0.05], show_filtering_evolution="no")
d["S3"] = False
d["wse_adj_S3"] = np.nan
half_durum = {}
for hz, g in d.groupby("hazne"):
    ev = g.copy()
    ev["lake_id"] = ev["lake_id"].astype(str)
    ev["filter_flag"] = 1
    esik = half.calibrate_heuristic_thresholds(ev, muhafazakar, by_crid_scenario=[False, False, False],
                                               by_pass_id=[False, False, True], by_ice=[True, True, True])
    deneme = "1_strict"
    f, nw, durum, _, _ = half.apply_customized_filter(
        ev, esik, wse_std_threshold_bounds=[0, 3], wse_u_threshold_bounds=[0, 0.5], xtrk_dist_threshold_bounds=[0, 75000],
        wse_std_ice_min=3, wse_u_ice_min=0.1, allow_major_gap="no", max_temporal_gap=90, min_temporal_range=365, **ortak_ayar)
    if durum == "fail":
        deneme = "2_lenient"
        f, nw, durum, _, _ = half.apply_customized_filter(
            ev, esik, wse_std_threshold_bounds=[0.5, 5], wse_u_threshold_bounds=[0.1, 0.5],
            xtrk_dist_threshold_bounds=[0, 75000], wse_std_ice_min=5, wse_u_ice_min=0.1, allow_major_gap="yes",
            max_temporal_gap=90, min_temporal_range=365, **ortak_ayar)
    if durum == "fail":
        deneme = "3_tukey"
        f, nw, durum = half.apply_baseline_tukey_filter(ev, "(quality_f == 0) & (xovr_cal_q == 0) & (ice_clim_f < 2)",
                                                        multiplier=3, lower_q=0.25, upper_q=0.75, iteration_n=5)
    if durum == "fail" or f is None or len(f) == 0:
        half_durum[hz] = "4_none"
        continue
    _, _, f = half.sp_cycle_adjustment(f.copy())
    f = f[f["wse_adjusted"].notna()] if "wse_adjusted" in f else f
    secili = d.index[d["hazne"].eq(hz) & d["index_col"].isin(f["index_col"])]
    d.loc[secili, "S3"] = True
    eslem = f.set_index("index_col")["wse_adjusted"] if "wse_adjusted" in f else f.set_index("index_col")["wse"]
    d.loc[secili, "wse_adj_S3"] = d.loc[secili, "index_col"].map(eslem).values
    half_durum[hz] = deneme
    print(f"  HALF {hz}: {deneme}, {len(secili)}/{len(g)} tutuldu", flush=True)

SUZ = ["S0", "S1", "S1k3", "S2", "S3"]
cikti = d[["hazne", "lake_id", "time", "time_str", "wse", "wse_u", "wse_std", "xtrk_dist", "quality_f", "xovr_cal_q",
           "cycle_id", "pass_id", "crid", "area_total"] + SUZ + ["wse_adj_S3"]]
cikti.to_csv(SONUC / "suzgec_gozlem.csv", index=False)
oz = d.groupby("hazne").agg(n=("wse", "size"), **{s: (s, "sum") for s in SUZ})
oz["half_deneme"] = pd.Series(half_durum)
for s in SUZ:
    oz[f"{s}_oran"] = (oz[s] / oz["n"]).round(3)
# Süzgeçler arası seviye farkı: hazne başına (S − S0) medyan WSE farkı yerine, ortak ayın medyanları (S1/S2/S3 ↔ S0) — KEŞİF ölçüsü
d["ay"] = d["datetime"].dt.to_period("M")
for s in ("S1", "S2", "S3"):
    fk = []
    for hz, g in d.groupby("hazne"):
        a0 = g[g["S0"]].groupby("ay")["wse"].median()
        col = "wse_adj_S3" if s == "S3" else "wse"
        a1 = g[g[s]].groupby("ay")[col].median()
        ort = a0.index.intersection(a1.index)
        fk.append((hz, round(float((a1[ort] - a0[ort]).abs().median()), 3) if len(ort) else np.nan, len(ort)))
    oz[f"{s}_S0_aylik_fark_medyan_m"] = pd.Series({h: v for h, v, _ in fk})
    oz[f"{s}_S0_ortak_ay"] = pd.Series({h: n for h, _, n in fk})
oz.to_csv(SONUC / "suzgec_ozet.csv")
print(oz.to_string())

kir_oz = {}
if len(kir):
    kir_oz = {"cift_gecis": int(len(kir)), "hazne": int(kir["hazne"].nunique()),
              "wse_aralik_medyan_m": round(float(kir["wse_aralik_m"].median()), 3),
              "wse_aralik_p90_m": round(float(kir["wse_aralik_m"].quantile(0.9)), 3),
              "gt_0_10m": int((kir["wse_aralik_m"] > 0.10).sum()),
              "crid_ciftleri": kir["cridler"].value_counts().head(5).to_dict()}
print("B5 crid kırılması (KEŞİF):", kir_oz)

sj = json.loads((SONUC / "sayilar.json").read_text())
sj["suzgec"] = {"n_gecerli_kayit": int(n_gecerli), "n_tekil": int(len(d)),
                "toplam": {s: int(d[s].sum()) for s in SUZ},
                "hazne": {hz: {s: int(oz.loc[hz, s]) for s in SUZ} | {"n": int(oz.loc[hz, "n"]), "half": half_durum.get(hz)}
                          for hz in oz.index},
                "s2_xtrk_vekil_m": list(XTRK_S2), "half_commit": "cb0047e", "crid_kirilma": kir_oz}
(SONUC / "sayilar.json").write_text(json.dumps(sj, ensure_ascii=False, indent=1))
print("03_suzgec tamam")
