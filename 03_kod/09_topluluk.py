"""M001 — 09_topluluk.py: ön kayıt §4.2 bileşen topluluğu ve varyans ayrıştırma (S × H × V; E0 sabit).

Girdi : 04_sonuc/suzgec_gozlem.csv, hydrocron_tam.csv (H0 çiftleri, 04 ile aynı), hipsometri_h1_cift.csv (H1 çiftleri, 06),
        hizalama_wse.csv (V1 seviyeleri, 07; satır sırası suzgec_gozlem ile aynı), sayilar.json["hipsometri_h1"]["tam"].
Çıktı : 04_sonuc/topluluk_egri.csv (hazne × H × V eğrisi), topluluk_dS.csv (hazne × ay × üye ΔS, hm³),
        topluluk_pay.csv (birim × kural × etki: pay, %95 GA, ay sayısı), sayilar.json["topluluk"].
Üyeler: S {S0, S1, S2*, S3} × H {H0, H1} × V {V0, V1} = 16. H0 ana = K0, duyarlılık = K8 (§4.4).
Tek gözlemli faktöriyel SS: S, H, V, SH, SV, HV, kalan (SHV); aylar üzerinde toplanır. Bootstrap: 3 aylık hareketli blok, 2000, tohum 42.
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
S_UYE, H_UYE, V_UYE = ["S0", "S1", "S2", "S3"], ["H0", "H1"], ["V0", "V1"]
ETKI = ["S", "H", "V", "SH", "SV", "HV", "kalan"]
EN_AZ_CIFT, EN_AZ_ARALIK, ASIRI = 8, 1.0, 1.5
N_BOOT, TOHUM, BLOK = 2000, 42, 3

# --- gözlemler ve seviyeler -------------------------------------------------------------------------------
s = pd.read_csv(SONUC / "suzgec_gozlem.csv", dtype={"lake_id": str, "crid": str})
w = pd.read_csv(SONUC / "hizalama_wse.csv", dtype={"lake_id": str, "crid": str})
assert len(s) == len(w) and (s["time_str"].values == w["time_str"].values).all(), "hizalama_wse satır sırası farklı"
s["datetime"] = pd.to_datetime(s["time"], unit="s", origin=pd.Timestamp("2000-01-01"))
s["ay"] = s["datetime"].dt.to_period("M")
for u in S_UYE:
    s[f"h_V0_{u}"] = np.where(s[u].astype(bool), s["wse_adj_S3"] if u == "S3" else s["wse"], np.nan)
    s[f"h_V1_{u}"] = w[f"wse_V1_{u}"]
# V1 eğrisi her S üyesi için o üyenin zincir kaymalarıyla: eğri çiftleri ile üye seviyeleri
# aynı düşey referansı paylaşır; doğrusal A(h)'de sabit kayma ΔS'yi değiştirmez, yalnız zincirler arası basamak etkiler.
OFS = pd.read_csv(SONUC / "hizalama_ofset.csv").set_index(["uye", "hazne", "zincir"])["ofset_m"]
ZINCIR = s.assign(z=np.where(s["crid"] == "PGD0", "PGD", "PID")).drop_duplicates(["hazne", "time"]).set_index(["hazne", "time"])["z"]


def v1_hizala(g, uye):
    z = ZINCIR.reindex(list(zip(g["hazne"], g["time"])))
    if z.isna().any():  # optik çiftin zamanı gözlem tablosunda yoksa zincir bilinmez → çift atılır
        g = g[z.notna().to_numpy()].copy(); z = z.dropna()
    of = OFS.reindex(list(zip([uye] * len(g), g["hazne"], z.to_numpy()))).fillna(0).to_numpy()
    g = g.copy(); g["wse"] = g["wse"].to_numpy() - of
    return g

# --- H0 çiftleri (04_hipsometri ile aynı) -----------------------------------------------------------------
h = pd.read_csv(SONUC / "hydrocron_birlesik.csv", dtype={"lake_id": str, "crid": str})
h = h[(h["time"] != FILL) & (h["wse"] != FILL)]
ek = h[["hazne", "lake_id", "time", "crid", "partial_f", "p_ref_area"]].drop_duplicates(
    subset=["hazne", "lake_id", "time", "crid"])
d = s.merge(ek, on=["hazne", "lake_id", "time", "crid"], how="left", validate="one_to_one")
s1 = d[d["S1"].astype(bool)].copy()
s1["oran"] = s1["area_total"] / s1["p_ref_area"]
temiz = s1["oran"] <= ASIRI
H0_KURAL = {"K0": s1["partial_f"].eq(0) & temiz,
            "K8": (s1["partial_f"].eq(0) | (s1["partial_f"].eq(1) & (s1["oran"] >= 0.8))) & temiz}
h1c = pd.read_csv(SONUC / "hipsometri_h1_cift.csv")
h1c = h1c[h1c["yontem"] == "H1"]


def ciftler(hk):
    """hazne → {'H0': (time, wse, alan), 'H1': ...}"""
    c0 = s1[H0_KURAL[hk]][["hazne", "time", "wse", "area_total"]].rename(columns={"area_total": "alan"})
    c1 = h1c[["hazne", "time", "wse", "alan_km2"]].rename(columns={"alan_km2": "alan"})
    return {"H0": c0, "H1": c1}


def egri_kur(g):
    if len(g) < EN_AZ_CIFT or g["wse"].max() - g["wse"].min() < EN_AZ_ARALIK:
        return None
    b, a, b_lo, _ = theilslopes(g["alan"], g["wse"])
    return a, b, b_lo


def aylik_dS(seviye, ay, a, b):
    hs = seviye.groupby(ay).median()
    out = {}
    for ay in hs.index[1:]:
        if ay - 1 in hs.index:
            h1, h2 = hs[ay - 1], hs[ay]
            out[str(ay)] = a * (h2 - h1) + b / 2 * (h2 ** 2 - h1 ** 2)
    return out


# --- ayrıştırma -------------------------------------------------------------------------------------------
def ss(x):
    """x: (ay, 4, 2, 2) → (ay, 7) kareler toplamı; tek gözlemli faktöriyel, kalan = SHV."""
    m = x.mean(axis=(1, 2, 3), keepdims=True)
    a, b, c = x.shape[1:]
    ms = x.mean(axis=(2, 3), keepdims=True)
    mh = x.mean(axis=(1, 3), keepdims=True)
    mv = x.mean(axis=(1, 2), keepdims=True)
    msh = x.mean(axis=3, keepdims=True)
    msv = x.mean(axis=2, keepdims=True)
    mhv = x.mean(axis=1, keepdims=True)
    top = ((x - m) ** 2).sum(axis=(1, 2, 3))
    S = b * c * ((ms - m) ** 2).sum(axis=(1, 2, 3))
    H = a * c * ((mh - m) ** 2).sum(axis=(1, 2, 3))
    V = a * b * ((mv - m) ** 2).sum(axis=(1, 2, 3))
    SH = c * ((msh - ms - mh + m) ** 2).sum(axis=(1, 2, 3))
    SV = b * ((msv - ms - mv + m) ** 2).sum(axis=(1, 2, 3))
    HV = a * ((mhv - mh - mv + m) ** 2).sum(axis=(1, 2, 3))
    kalan = top - S - H - V - SH - SV - HV
    return np.column_stack([S, H, V, SH, SV, HV, kalan])


def paylar(ssa):
    t = ssa.sum()
    return ssa.sum(axis=0) / t if t > 0 else np.full(len(ETKI), np.nan)


def bootstrap(ssa, rng):
    n = len(ssa)
    if n < BLOK:
        return np.full((2, len(ETKI)), np.nan)
    sonuc = np.empty((N_BOOT, len(ETKI)))
    for i in range(N_BOOT):
        bas = rng.integers(0, n - BLOK + 1, size=int(np.ceil(n / BLOK)))
        idx = np.concatenate([np.arange(b0, b0 + BLOK) for b0 in bas])[:n]
        sonuc[i] = paylar(ssa[idx])
    return np.nanpercentile(sonuc, [2.5, 97.5], axis=0)


def calistir(hk):
    cf = ciftler(hk)
    egri, dS = [], []
    for hz in ULKE:
        for H in H_UYE:
            for V in V_UYE:
                for S_e in (["tum"] if V == "V0" else S_UYE):
                    g = cf[H][cf[H]["hazne"] == hz].copy()
                    if V == "V1":
                        g = v1_hizala(g, S_e)
                    e = egri_kur(g)
                    kaynak = H
                    if e is None and H == "H0":  # kural: seçenek yok → H1 ile doldur
                        g = cf["H1"][cf["H1"]["hazne"] == hz].copy()
                        if V == "V1":
                            g = v1_hizala(g, S_e)
                        e, kaynak = egri_kur(g), "H1(dolgu)"
                    egri.append({"kural": hk, "hazne": hz, "S": S_e, "H": H, "V": V, "kaynak": kaynak, "n_cift": len(g),
                                 "a": float(e[0]) if e else np.nan, "b": float(e[1]) if e else np.nan,
                                 "b_km2_m": round(float(e[1]), 3) if e else np.nan,
                                 "b_lo": round(float(e[2]), 3) if e else np.nan})
                    if e is None:
                        continue
                    for S in (S_UYE if S_e == "tum" else [S_e]):
                        m = (s["hazne"] == hz) & s[f"h_{V}_{S}"].notna()
                        for ay, v in aylik_dS(s.loc[m, f"h_{V}_{S}"], s.loc[m, "ay"], e[0], e[1]).items():
                            dS.append({"kural": hk, "hazne": hz, "ulke": ULKE[hz], "ay": ay, "S": S, "H": H, "V": V, "dS_hm3": v})
    return pd.DataFrame(egri), pd.DataFrame(dS)


def kup(df):
    """hazne/birim × ay tablosu → (ay, 4, 2, 2) dizisi; yalnız 16 üyenin hepsi olan aylar."""
    p = df.pivot_table(index="ay", columns=["S", "H", "V"], values="dS_hm3")
    tam = [(a, b, c) for a in S_UYE for b in H_UYE for c in V_UYE]
    if any(k not in p.columns for k in tam):
        return [], np.empty((0, 4, 2, 2))
    p = p[tam].dropna()
    return list(p.index), p.to_numpy().reshape(len(p), 4, 2, 2)


rng = np.random.default_rng(TOHUM)
sj = json.loads((SONUC / "sayilar.json").read_text())
tam_optik = bool(sj.get("hipsometri_h1", {}).get("tam", False))
tum_egri, tum_dS, tum_pay, ozet = [], [], [], {}
for hk in H0_KURAL:
    egri, dS = calistir(hk)
    tum_egri.append(egri)
    tum_dS.append(dS)
    ortak = {}
    for hz in ULKE:
        aylar, x = kup(dS[dS["hazne"] == hz])
        ortak[hz] = set(aylar)
        if not aylar:
            tum_pay.append({"kural": hk, "birim": hz, "etki": "-", "n_ay": 0})
            continue
        ssa = ss(x)
        pay, ga = paylar(ssa), bootstrap(ssa, rng)
        tum_pay += [{"kural": hk, "birim": hz, "etki": et, "pay": pay[i], "lo": ga[0, i], "hi": ga[1, i], "n_ay": len(aylar),
                     "ort_mutlak_dS_hm3": float(np.abs(x).mean())} for i, et in enumerate(ETKI)]
    # havza ve ülke toplamı: ay başına ortak hücresi olan hazneler
    dS["ortak"] = [a in ortak[hz] for hz, a in zip(dS["hazne"], dS["ay"])]
    for birim, maske in [("Havza", dS["ortak"])] + [(u, dS["ortak"] & (dS["ulke"] == u)) for u in ["TR", "SY", "IQ"]]:
        t = dS[maske].groupby(["ay", "S", "H", "V"], as_index=False).agg(dS_hm3=("dS_hm3", "sum"), n_hazne=("hazne", "nunique"))
        aylar, x = kup(t)
        if not aylar:
            continue
        ssa = ss(x)
        pay, ga = paylar(ssa), bootstrap(ssa, rng)
        nh = t.groupby("ay")["n_hazne"].first()
        tum_pay += [{"kural": hk, "birim": birim, "etki": et, "pay": pay[i], "lo": ga[0, i], "hi": ga[1, i], "n_ay": len(aylar),
                     "ort_mutlak_dS_hm3": float(np.abs(x).mean()), "hazne_ay_ort": round(float(nh.mean()), 2)}
                    for i, et in enumerate(ETKI)]

egri = pd.concat(tum_egri, ignore_index=True)
dS = pd.concat(tum_dS, ignore_index=True).drop(columns=["ortak"])
pay = pd.DataFrame(tum_pay)
egri.to_csv(SONUC / "topluluk_egri.csv", index=False)
dS.to_csv(SONUC / "topluluk_dS.csv", index=False)
pay.to_csv(SONUC / "topluluk_pay.csv", index=False)
pd.set_option("display.width", 220)
print(pay.pivot_table(index=["kural", "birim"], columns="etki", values="pay").reindex(columns=ETKI).round(3).to_string())

# --- H2: hazne S payı ↔ q0 sayısı (ana kural K0) --------------------------------------------------------
q0 = s[s["S0"].astype(bool)].drop_duplicates(["hazne", "time"]).groupby("hazne").size().reindex(list(ULKE), fill_value=0)
sp = pay[(pay["kural"] == "K0") & (pay["etki"] == "S") & pay["birim"].isin(list(ULKE))].set_index("birim")["pay"]
ortak_hz = [hz for hz in ULKE if hz in sp.index and not np.isnan(sp[hz])]
x_q, y_s = q0[ortak_hz].to_numpy(), sp[ortak_hz].to_numpy()
rho = float(spearmanr(x_q, y_s).statistic) if len(ortak_hz) >= 3 else np.nan
bs = []
for _ in range(N_BOOT):
    i = rng.integers(0, len(ortak_hz), len(ortak_hz))
    if len(set(x_q[i])) > 1 and len(set(y_s[i])) > 1:
        bs.append(spearmanr(x_q[i], y_s[i]).statistic)
rho_ga = np.nanpercentile(bs, [2.5, 97.5]) if bs else [np.nan, np.nan]
print("H2: ρ(q0, S payı) =", round(rho, 3), "GA", np.round(rho_ga, 3), "| hazne", len(ortak_hz))


def r3(v):
    return None if v is None or (isinstance(v, float) and np.isnan(v)) else round(float(v), 3)


sj["topluluk"] = {
    "kural": "00_TASARIM §9 2026-12-07 08:30", "uye": 16, "optik_tam": tam_optik, "etiket": "tam" if tam_optik else "kısmi",
    "dolgu_H0": {hk: sorted(egri.loc[(egri["kural"] == hk) & (egri["kaynak"] == "H1(dolgu)") & (egri["V"] == "V0"), "hazne"])
                 for hk in H0_KURAL},
    "pay": {f"{r.kural}_{r.birim}_{r.etki}": {"pay": r3(r.pay), "lo": r3(r.lo), "hi": r3(r.hi), "n_ay": int(r.n_ay)}
            for r in pay.itertuples() if r.etki != "-"},
    "q0": {hz: int(q0[hz]) for hz in ULKE},
    "H2_rho": r3(rho), "H2_ga": [r3(rho_ga[0]), r3(rho_ga[1])], "H2_hazne": len(ortak_hz)}
(SONUC / "sayilar.json").write_text(json.dumps(sj, ensure_ascii=False, indent=1))
print("09_topluluk tamam", "(tam)" if tam_optik else "(kısmi: 05_optik_alan 60/60 değil)")
