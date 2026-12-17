"""M001 — 10_yillik.py: ön kayıt H3 (ülke 2025 ↔ 2024 ΔS farkının işareti) ve fiziksel tutarlı küme duyarlılığı.

Girdi : 04_sonuc/suzgec_gozlem.csv, hizalama_wse.csv (09 ile aynı üye seviyeleri), topluluk_egri.csv (09; a, b),
        hipsometri_h1_egri.csv (06; tutarlılık ölçütü), veri_dis/atl13_swot_matchups_pld203.json (ATL13 ölçütü).
Çıktı : 04_sonuc/yillik_dS.csv (kural × küme × hazne × yıl × üye), yillik_H3.csv (kural × küme × ülke), sayilar.json["yillik"].
Yıllık ΔS = ∫A(h)dh yıl sonu aylık medyan seviyeleri arasında (Ara; yoksa Kas; yoksa Oca y+1). 2026 kısmi (Ara 2025 → Kas 2026).
Zaman: UTC (LakeSP time = 2000-01-01'den saniye)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parents[1]
SONUC = KOK / "04_sonuc"
ATL13 = KOK / "veri_dis" / "atl13_swot_matchups_pld203.json"
ULKE = {"Keban": "TR", "Karakaya": "TR", "Ataturk": "TR", "Birecik": "TR", "Ilisu": "TR",
        "Tisrin": "SY", "Tabka_Esad": "SY", "Musul": "IQ", "Haditha": "IQ", "Tharthar": "IQ"}
S_UYE, H_UYE, V_UYE = ["S0", "S1", "S2", "S3"], ["H0", "H1"], ["V0", "V1"]
UYELER = [(a, b, c) for a in S_UYE for b in H_UYE for c in V_UYE]
YILLAR = [2024, 2025, 2026]
ATL13_ESIK, N_MIN = 1.0, 3

# --- üye seviyeleri (09 ile aynı) ---------------------------------------------------------------------------
s = pd.read_csv(SONUC / "suzgec_gozlem.csv", dtype={"lake_id": str, "crid": str})
w = pd.read_csv(SONUC / "hizalama_wse.csv", dtype={"lake_id": str, "crid": str})
assert len(s) == len(w) and (s["time_str"].values == w["time_str"].values).all()
s["ay"] = pd.to_datetime(s["time"], unit="s", origin=pd.Timestamp("2000-01-01")).dt.to_period("M")
for u in S_UYE:
    s[f"h_V0_{u}"] = np.where(s[u].astype(bool), s["wse_adj_S3"] if u == "S3" else s["wse"], np.nan)
    s[f"h_V1_{u}"] = w[f"wse_V1_{u}"]
egri = pd.read_csv(SONUC / "topluluk_egri.csv")
assert {"a", "b"} <= set(egri.columns), "09_topluluk yeniden çalıştırılmalı (a, b sütunları)"


def yil_sonu(hs, y):
    for p in [pd.Period(f"{y}-12", "M"), pd.Period(f"{y}-11", "M"), pd.Period(f"{y + 1}-01", "M")]:
        if p in hs.index:
            return hs[p]
    return np.nan


# --- (b) fiziksel tutarlı küme ------------------------------------------------------------------------------
h1 = pd.read_csv(SONUC / "hipsometri_h1_egri.csv")
h1 = h1[h1["yontem"] == "H1"].set_index("hazne")
e = pd.DataFrame([dict(r, hazne=hz) for hz, rs in json.loads(ATL13.read_text())["eslesme"].items() for r in rs])
e["anahtar"] = e["swot_zaman"].str[:19]
_es = pd.read_csv(SONUC / "tisrin_zaman_esleme.csv").set_index("diger_zaman")["tutulan_zaman"]  # Tişrin birleşik kayıt
e["anahtar"] = e["anahtar"].map(_es).fillna(e["anahtar"])
s["anahtar"] = s["time_str"].str[:19]
m = e.merge(s.drop_duplicates(["hazne", "anahtar"]), on=["hazne", "anahtar"], how="inner", validate="many_to_one")
m = m[m["S0"].astype(bool)]
m["mutlak"] = (m["atl13_medyan_iyi"] - m["wse"]).abs()
tani = {}
for hz in ULKE:
    rho = h1["rho"].get(hz, np.nan)
    blo = h1["b_lo"].get(hz, np.nan)
    ma = m.loc[m["hazne"] == hz, "mutlak"]
    atl = float(ma.median()) if len(ma) >= N_MIN else np.nan
    neden = []
    if not rho > 0:
        neden.append("rho<=0")
    if not blo > 0:
        neden.append("b_lo<=0")
    if atl > ATL13_ESIK:
        neden.append("ATL13>1m")
    tani[hz] = {"rho_H1": round(float(rho), 3), "b_lo_H1": round(float(blo), 3), "atl13_q0_medyan_m": None if np.isnan(atl) else round(atl, 3),
                "n_atl13_q0": int(len(ma)), "tutarli": not neden, "neden": neden}
KUME = {"tum": list(ULKE), "tutarli": [hz for hz in ULKE if tani[hz]["tutarli"]]}
print("tutarlı küme:", KUME["tutarli"])
print("düşen:", {hz: t["neden"] for hz, t in tani.items() if not t["tutarli"]})

# --- (a) yıllık ΔS -------------------------------------------------------------------------------------------
satir = []
for r in egri.dropna(subset=["a"]).itertuples():
    for S in (S_UYE if getattr(r, "S", "tum") == "tum" else [r.S]):  # V1 eğrisi üye başına (09)
        col = f"h_{r.V}_{S}"
        hs = s.loc[(s["hazne"] == r.hazne) & s[col].notna()].groupby("ay")[col].median()
        for y in YILLAR:
            h_1, h_2 = yil_sonu(hs, y - 1), yil_sonu(hs, y)
            if np.isnan(h_1) or np.isnan(h_2):
                continue
            satir.append({"kural": r.kural, "hazne": r.hazne, "ulke": ULKE[r.hazne], "yil": y, "S": S, "H": r.H, "V": r.V,
                          "dS_hm3": r.a * (h_2 - h_1) + r.b / 2 * (h_2 ** 2 - h_1 ** 2)})
yd = pd.DataFrame(satir)
yd.to_csv(SONUC / "yillik_dS.csv", index=False)

h3, ozet = [], {}
for kural in sorted(yd["kural"].unique()):
    k = yd[yd["kural"] == kural]
    # hazne ancak 16 üyenin hepsinde 2024 ve 2025 varsa
    sayi = k[k["yil"].isin([2024, 2025])].groupby("hazne").size()
    tam_hz = set(sayi[sayi == 2 * len(UYELER)].index)
    for kume, hz_list in KUME.items():
        for birim in ["TR", "SY", "IQ", "Havza"]:
            hz_b = [hz for hz in hz_list if hz in tam_hz and (birim == "Havza" or ULKE[hz] == birim)]
            if not hz_b:
                h3.append({"kural": kural, "kume": kume, "birim": birim, "n_hazne": 0})
                continue
            t = k[k["hazne"].isin(hz_b)].pivot_table(index=["S", "H", "V"], columns="yil", values="dS_hm3", aggfunc="sum")
            d = (t[2025] - t[2024]).reindex(UYELER)
            isaret = np.sign(d)
            cogun = np.sign(np.median(d))
            azinlik = d.index[isaret != cogun]
            ayiran = {b: dict(pd.Series([u[i] for u in azinlik]).value_counts()) if len(azinlik) else {} for i, b in enumerate("SHV")}
            h3.append({"kural": kural, "kume": kume, "birim": birim, "n_hazne": len(hz_b), "hazneler": "+".join(hz_b),
                       "d_medyan_hm3": float(np.median(d)), "d_p5": float(np.percentile(d, 5)), "d_p95": float(np.percentile(d, 95)),
                       "dS2024_medyan": float(t[2024].median()), "dS2025_medyan": float(t[2025].median()),
                       "n_pozitif": int((d > 0).sum()), "n_negatif": int((d < 0).sum()),
                       "isaret_saglam": bool(len(azinlik) == 0), "P5_P95_sifir_iceriyor": bool(np.percentile(d, 5) <= 0 <= np.percentile(d, 95)),
                       "ayiran_uyeler": json.dumps({b: {kk: int(v) for kk, v in x.items()} for b, x in ayiran.items()}, ensure_ascii=False)})
h3 = pd.DataFrame(h3)
h3.to_csv(SONUC / "yillik_H3.csv", index=False)
pd.set_option("display.width", 250)
print(h3.drop(columns=["hazneler", "ayiran_uyeler"], errors="ignore").round(1).to_string())

# --- (b) havza/ülke varyans payları, tutarlı küme (09 ile aynı ayrıştırma; ss/paylar/bootstrap 09'dan kopya) ----------
ETKI = ["S", "H", "V", "SH", "SV", "HV", "kalan"]
N_BOOT, TOHUM, BLOK = 2000, 42, 3


def ss(x):
    m = x.mean(axis=(1, 2, 3), keepdims=True)
    a, b, c = x.shape[1:]
    ms, mh, mv = x.mean(axis=(2, 3), keepdims=True), x.mean(axis=(1, 3), keepdims=True), x.mean(axis=(1, 2), keepdims=True)
    msh, msv, mhv = x.mean(axis=3, keepdims=True), x.mean(axis=2, keepdims=True), x.mean(axis=1, keepdims=True)
    top = ((x - m) ** 2).sum(axis=(1, 2, 3))
    S = b * c * ((ms - m) ** 2).sum(axis=(1, 2, 3))
    H = a * c * ((mh - m) ** 2).sum(axis=(1, 2, 3))
    V = a * b * ((mv - m) ** 2).sum(axis=(1, 2, 3))
    SH = c * ((msh - ms - mh + m) ** 2).sum(axis=(1, 2, 3))
    SV = b * ((msv - ms - mv + m) ** 2).sum(axis=(1, 2, 3))
    HV = a * ((mhv - mh - mv + m) ** 2).sum(axis=(1, 2, 3))
    return np.column_stack([S, H, V, SH, SV, HV, top - S - H - V - SH - SV - HV])


def paylar(ssa):
    t = ssa.sum()
    return ssa.sum(axis=0) / t if t > 0 else np.full(len(ETKI), np.nan)


def bootstrap(ssa, rng):
    n = len(ssa)
    if n < BLOK:
        return np.full((2, len(ETKI)), np.nan)
    out = np.empty((N_BOOT, len(ETKI)))
    for i in range(N_BOOT):
        bas = rng.integers(0, n - BLOK + 1, size=int(np.ceil(n / BLOK)))
        out[i] = paylar(ssa[np.concatenate([np.arange(b0, b0 + BLOK) for b0 in bas])[:n]])
    return np.nanpercentile(out, [2.5, 97.5], axis=0)


def kup(df):
    p = df.pivot_table(index="ay", columns=["S", "H", "V"], values="dS_hm3")
    if any(k not in p.columns for k in UYELER):
        return [], np.empty((0, 4, 2, 2))
    p = p[UYELER].dropna()
    return list(p.index), p.to_numpy().reshape(len(p), 4, 2, 2)


rng = np.random.default_rng(TOHUM)
td = pd.read_csv(SONUC / "topluluk_dS.csv")
pay_t = []
for kural in sorted(td["kural"].unique()):
    k = td[(td["kural"] == kural) & td["hazne"].isin(KUME["tutarli"])].copy()
    ortak = {hz: set(kup(k[k["hazne"] == hz])[0]) for hz in KUME["tutarli"]}
    k = k[[a in ortak[hz] for hz, a in zip(k["hazne"], k["ay"])]]
    for birim in ["Havza", "TR", "SY", "IQ"]:
        t = k if birim == "Havza" else k[k["ulke"] == birim]
        t = t.groupby(["ay", "S", "H", "V"], as_index=False).agg(dS_hm3=("dS_hm3", "sum"), n_hazne=("hazne", "nunique"))
        aylar, x = kup(t)
        if not aylar:
            continue
        sa = ss(x)
        p, ga = paylar(sa), bootstrap(sa, rng)
        pay_t += [{"kural": kural, "birim": birim, "etki": et, "pay": p[i], "lo": ga[0, i], "hi": ga[1, i], "n_ay": len(aylar),
                   "hazne_ay_ort": round(float(t.groupby("ay")["n_hazne"].first().mean()), 2)} for i, et in enumerate(ETKI)]
pay_t = pd.DataFrame(pay_t)
pay_t.to_csv(SONUC / "topluluk_pay_tutarli.csv", index=False)
print(pay_t.pivot_table(index=["kural", "birim"], columns="etki", values="pay").reindex(columns=ETKI).round(3).to_string())

sj = json.loads((SONUC / "sayilar.json").read_text())
tam_optik = bool(sj.get("hipsometri_h1", {}).get("tam", False))
sj["yillik"] = {"kural": "00_TASARIM §9 2026-12-07 20:25", "etiket": "tam" if tam_optik else "kısmi", "tani": tani,
                "kume_tutarli": KUME["tutarli"],
                "H3": {f"{r.kural}_{r.kume}_{r.birim}": {k: ((None if np.isnan(v) else round(v, 1)) if isinstance(v, float) else v)
                                                        for k, v in r._asdict().items() if k not in ("Index", "kural", "kume", "birim")}
                       for r in h3.itertuples()},
                "pay_tutarli": {f"{r.kural}_{r.birim}_{r.etki}": {"pay": round(float(r.pay), 3), "lo": round(float(r.lo), 3),
                                                                  "hi": round(float(r.hi), 3), "n_ay": int(r.n_ay)}
                                for r in pay_t.itertuples()}}
(SONUC / "sayilar.json").write_text(json.dumps(sj, ensure_ascii=False, indent=1, default=lambda o: None if pd.isna(o) else o))
print("10_yillik tamam", "(tam)" if tam_optik else "(kısmi)")
