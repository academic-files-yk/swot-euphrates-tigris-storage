"""M001 — 08_dis_bolge.py: ön kayıt §4.3 dış bölge (mutlak) — S bileşeninin USGS göl seviyeleriyle doğrulaması; B8 aktarım keşfi.

Girdi : A0 önbelleği veri_dis/usgs/ (ozet_usgs.json + usgs_<istasyon>_seviye_m.csv, günlük ortalama, m);
        Hydrocron LakeSP_D PriorLake (03_suzgec ile aynı alanlar/dönem) → 04_sonuc/dis_bolge_hydrocron.csv (önbellek; --yenile).
Çıktı : 04_sonuc/dis_bolge_gol.csv (göl × süzgeç ölçütleri), 04_sonuc/dis_bolge_ozet.csv, sayilar.json["dis_bolge"].
Süzgeçler 03_suzgec.py ile birebir aynı ayarlar (S0, S1 k=5, S1k3, S2* 10–60 km, S3 HALF strict→lenient→Tukey + sp_cycle_adjustment).
Datum: USGS yerel/NAVD88 ↔ SWOT EGM2008 → göl başına medyan(SWOT − USGS) ofseti çıkarılır; mutlak bias yorumlanmaz.
Zaman: UTC (LakeSP time = 2000-01-01'den saniye; eşleşme UTC günü). Tohum 42."""
import io
import json
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy.stats import spearmanr, wilcoxon

warnings.filterwarnings("ignore")
KOK = Path(__file__).resolve().parents[1]
SONUC = KOK / "04_sonuc"
A0 = Path(os.environ.get("M001_A0", KOK / "veri_dis" / "usgs"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "_dis"))
import half_v1_functions as half  # noqa: E402

TOHUM = 42
rng = np.random.default_rng(TOHUM)
np.random.seed(TOHUM)
FILL = -999999999999
ALAN = ("lake_id,time,time_str,wse,wse_u,wse_std,area_total,area_tot_u,xtrk_dist,quality_f,partial_f,dark_frac,xovr_cal_q,"
        "ice_clim_f,ice_dyn_f,cycle_id,pass_id,crid,PLD_version,collection_shortname,p_ref_area")
URL = "https://soto.podaac.earthdatacloud.nasa.gov/hydrocron/v1/timeseries"
BAS, SON = "2023-07-01T00:00:00Z", "2026-11-30T23:59:59Z"
XTRK_S2 = (10_000, 60_000)
SUZ = ["S0", "S1", "S1k3", "S2", "S3"]
MIN_ES, MIN_DAY = 10, 6

# --- göller: PLD kimliği olan istasyonlar; aynı gölde küçük istasyon numarası ---
oz = json.loads((A0 / "ozet_usgs.json").read_text())
gol = {}
for ist in sorted(oz):
    v = oz[ist]
    if v.get("lake_id") and v["lake_id"] not in gol and (A0 / f"usgs_{ist}_seviye_m.csv").exists():
        gol[v["lake_id"]] = {"istasyon": ist, "ad": v["pld_ad"], "alan_km2": v["pld_alan_km2"]}
print("göl:", len(gol), flush=True)


def indir():
    parca = []
    for lid in gol:
        r = requests.get(URL, timeout=180, params={
            "feature": "PriorLake", "feature_id": lid, "start_time": BAS, "end_time": SON, "output": "csv",
            "fields": ALAN, "collection_name": "SWOT_L2_HR_LakeSP_D"})
        if not r.ok:
            print(f"  {lid}: HTTP {r.status_code}", flush=True)
            continue
        d = pd.read_csv(io.StringIO(r.json()["results"]["csv"]), dtype={"lake_id": str, "crid": str})
        d.insert(0, "hazne", lid)
        parca.append(d)
        print(f"  {lid} {gol[lid]['ad'][:25]}: {len(d)} kayıt", flush=True)
    t = pd.concat(parca, ignore_index=True)
    t.to_csv(SONUC / "dis_bolge_hydrocron.csv", index=False)
    return t


yol = SONUC / "dis_bolge_hydrocron.csv"
ham = (indir() if "--yenile" in sys.argv or not yol.exists()
       else pd.read_csv(yol, dtype={"hazne": str, "lake_id": str, "crid": str}))
print("şema:", list(ham.columns))
d = ham[(ham["time"] != FILL) & (ham["wse"] != FILL) & ham["time"].notna() & ham["wse"].notna()].copy()
for c in ("wse_u", "wse_std", "xtrk_dist"):
    d[c] = d[c].mask(d[c] == FILL, np.nan)
d["datetime"] = pd.to_datetime(d["time"], unit="s", origin=pd.Timestamp("2000-01-01"))
d = d.sort_values(["hazne", "time"], kind="mergesort").drop_duplicates(subset=["hazne", "time"], keep="first").copy()
d["index_col"] = range(len(d))

# --- S0, S1, S1k3, S2* (03_suzgec ile aynı) ---
d["S0"] = d["quality_f"] == 0
q01 = d["quality_f"].isin([0, 1])
for ad, k in (("S1", 5), ("S1k3", 3)):
    d[ad] = False
    for hz, g in d[q01].groupby("hazne"):
        med = g["wse"].median()
        mad = (g["wse"] - med).abs().median() or 1e-6
        d.loc[g.index, ad] = (g["wse"] - med).abs() <= k * 1.4826 * mad
d["S2"] = d["S0"] | ((d["quality_f"] == 1) & d["xtrk_dist"].abs().between(*XTRK_S2))

# --- S3 HALF (03_suzgec ile aynı yazar varsayılanları) ---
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
    try:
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
    except Exception as e:  # tek göl hatası işi durdurmaz
        half_durum[hz] = f"hata: {type(e).__name__}"
        continue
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
print("HALF:", pd.Series(half_durum).value_counts().to_dict(), flush=True)

# --- USGS eşleşmesi (aynı UTC günü) ---
d["gun"] = d["datetime"].dt.strftime("%Y-%m-%d")
usgs = {lid: pd.read_csv(A0 / f"usgs_{v['istasyon']}_seviye_m.csv").set_index("tarih")["seviye_m"] for lid, v in gol.items()}
d["usgs_m"] = [usgs[h].get(g, np.nan) for h, g in zip(d["hazne"], d["gun"])]
e = d[d["usgs_m"].notna()].copy()
print("örnek eşleşme:", e[["hazne", "gun", "wse", "usgs_m", "quality_f"]].head(3).to_dict("records"), flush=True)

satir = []
for hz, g in e.groupby("hazne"):
    n_tum = len(g)
    q0_oran = float((d.loc[d["hazne"] == hz, "quality_f"] == 0).mean())
    for s in SUZ:
        m = g[g[s]].copy()
        if len(m) < MIN_ES:
            satir.append({"lake_id": hz, "suzgec": s, "n": len(m)})
            continue
        m["w"] = m["wse_adj_S3"] if s == "S3" else m["wse"]
        fark = m["w"] - m["usgs_m"]  # fark_swot_eksi_usgs
        ofs = float(fark.median())
        r = fark - ofs
        m["ay"] = m["datetime"].dt.to_period("M")
        ay = m.groupby("ay").agg(sw=("w", "median"), us=("usgs_m", "mean")).sort_index()
        ard = ay.index.to_series().diff().apply(lambda x: getattr(x, "n", np.nan)) == 1
        dh = (ay["sw"].diff() - ay["us"].diff())[ard]
        satir.append({"lake_id": hz, "suzgec": s, "n": len(m), "tutma": round(len(m) / n_tum, 3),
                      "ofset_swot_eksi_usgs_m": round(ofs, 3), "ubrmse_m": round(float(fark.std(ddof=0)), 4),
                      "mae_merkezli_m": round(float(r.abs().mean()), 4), "p95_abs_m": round(float(r.abs().quantile(0.95)), 4),
                      "R": round(float(np.corrcoef(m["w"], m["usgs_m"])[0, 1]), 4),
                      "n_dh_ay": int(len(dh)), "rmse_dh_ay_m": round(float(np.sqrt((dh ** 2).mean())), 4) if len(dh) >= MIN_DAY else np.nan})
    for x in satir[-len(SUZ):]:
        x.update({"q0_oran": round(q0_oran, 3), "ad": gol[hz]["ad"], "alan_km2": gol[hz]["alan_km2"], "half": half_durum.get(hz)})
gd = pd.DataFrame(satir)
gd.to_csv(SONUC / "dis_bolge_gol.csv", index=False)


def boot_medyan(x, n=2000):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 5:
        return [np.nan, np.nan]
    b = np.median(rng.choice(x, (n, len(x)), replace=True), axis=1)
    return [round(float(np.percentile(b, 2.5)), 4), round(float(np.percentile(b, 97.5)), 4)]


ozet, karsi = {}, {}
for olc in ("ubrmse_m", "rmse_dh_ay_m", "p95_abs_m"):
    piv = gd.pivot(index="lake_id", columns="suzgec", values=olc)
    for s in SUZ:
        if s not in piv:
            continue
        ozet.setdefault(s, {})[olc] = {"n_gol": int(piv[s].notna().sum()), "medyan": round(float(piv[s].median()), 4),
                                       "ga95": boot_medyan(piv[s])}
        if s != "S0":
            ik = piv[["S0", s]].dropna()
            if len(ik) >= 6:
                fk = ik[s] - ik["S0"]
                karsi.setdefault(s, {})[olc] = {"n": int(len(ik)), "fark_medyan": round(float(fk.median()), 4),
                                                "iyi": int((fk < 0).sum()), "kotu": int((fk > 0).sum()),
                                                "wilcoxon_p": round(float(wilcoxon(fk).pvalue), 4) if (fk != 0).any() else 1.0}
tut = gd.groupby("suzgec")["tutma"].median().round(3).to_dict()
for s in SUZ:
    ozet.setdefault(s, {})["tutma_medyan"] = tut.get(s)

# --- B8 aktarım (KEŞİF): q0 oranı ↔ süzgeç kazancı; Fırat–Dicle q0 oranları ---
aktar = {}
piv = gd.pivot(index="lake_id", columns="suzgec", values="ubrmse_m")
q0 = gd.groupby("lake_id")["q0_oran"].first()
for s in ("S1", "S2", "S3"):
    ik = piv[["S0", s]].dropna()
    if len(ik) >= 8:
        rho = spearmanr(q0[ik.index], ik[s] - ik["S0"])
        aktar[s] = {"n": int(len(ik)), "rho": round(float(rho.statistic), 3), "p": round(float(rho.pvalue), 4)}
fd = pd.read_csv(SONUC / "suzgec_ozet.csv", index_col=0)
fd_q0 = (fd["S0"] / fd["n"]).round(3).to_dict()
aktar["abd_q0_aralik"] = [round(float(q0.min()), 3), round(float(q0.median()), 3), round(float(q0.max()), 3)]
aktar["firat_dicle_q0"] = fd_q0
aktar["firat_dicle_aralik_disi"] = sorted(h for h, v in fd_q0.items() if v < q0.min())

# --- KEŞİF (2026-12-06 20:40, ön kayıt dışı): S0 ↔ S3 aynı gözlem kümesinde (ikisinin de tuttuğu gözlemler) ---
# Plan içi karşılaştırma farklı gün kümelerinde; burada fark yalnız HALF'ın seviye düzeltmesinden (wse_adjusted) gelir.
ortak_gun = []
for hz, g in e[e["S0"] & e["S3"]].groupby("hazne"):
    if len(g) >= MIN_ES:
        ortak_gun.append({"lake_id": hz, "n": len(g), "ub_S0": float((g["wse"] - g["usgs_m"]).std(ddof=0)),
                          "ub_S3": float((g["wse_adj_S3"] - g["usgs_m"]).std(ddof=0))})
og = pd.DataFrame(ortak_gun)
if len(og) >= 6:
    fk = og["ub_S3"] - og["ub_S0"]
    aktar["ortak_gun_S3_S0_kesif"] = {"n_gol": int(len(og)), "ub_S0_medyan": round(float(og["ub_S0"].median()), 4),
                                      "ub_S3_medyan": round(float(og["ub_S3"].median()), 4), "iyi": int((fk < 0).sum()),
                                      "kotu": int((fk > 0).sum()),
                                      "wilcoxon_p": round(float(wilcoxon(fk).pvalue), 4) if (fk.abs() > 1e-9).any() else None}

oz_df = pd.DataFrame({s: {f"{k}_medyan": v["medyan"] for k, v in ozet[s].items() if isinstance(v, dict)} for s in ozet}).T
oz_df.to_csv(SONUC / "dis_bolge_ozet.csv")
print(oz_df.to_string())
print("S ↔ S0 (göl medyanı farkı, Wilcoxon):", json.dumps(karsi, ensure_ascii=False))
print("B8 aktarım (KEŞİF):", json.dumps(aktar, ensure_ascii=False))

sj = json.loads((SONUC / "sayilar.json").read_text())
sj["dis_bolge"] = {"n_gol": len(gol), "n_gol_eslesen": int(gd["lake_id"].nunique()), "n_eslesme_q03": int(len(e)),
                   "half": pd.Series(half_durum).value_counts().to_dict(), "ozet": ozet, "s_vs_s0": karsi, "aktarim_kesif": aktar}
(SONUC / "sayilar.json").write_text(json.dumps(sj, ensure_ascii=False, indent=1, default=float))
print("08_dis_bolge tamam")
