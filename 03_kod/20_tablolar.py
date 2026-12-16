"""M001 — 20_tablolar.py: ön kayıt §6 tabloları (00_TASARIM satır 66) — yalnız 04_sonuc dosyalarından, elle sayı yok.
Tablo 1 veri setleri (ürün, sürüm, dönem, kullanım, kayıt sayısı); Tablo 2 hazne özellikleri + gözlem sayıları (q0/q1, S0–S3);
Tablo 3 doğrulama ölçütleri: (a) dış bölge USGS gölleri (mutlak; medyan ve %95 GA), (b) Fırat–Dicle ATL13 v007 (göreli; V0)
ve iç tutarlılık duyarlılığı (19_atl13_tutarlilik, keşif). Ülke/havza ΔS sayıları Fig7/Fig8 ve yillik_H3.csv'de kalır (yineleme yok).
Çıktı: 04_sonuc/Tablo1.csv, Tablo2.csv, Tablo3.csv; 05_sekiller/Tablolar.md (üç çizgili düzen için Markdown);
sayilar.json 'tablo_*' anahtarları."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parents[1]
SONUC, SEKIL = KOK / "04_sonuc", KOK / "05_sekiller"
UYE = ["S0", "S1", "S2", "S3"]
AD = {"Ataturk": "Atatürk", "Ilisu": "Ilısu", "Tabka_Esad": "Tabqa (Assad)", "Tisrin": "Tishrin", "Musul": "Mosul"}


GOZ = pd.read_csv(Path(__file__).resolve().parents[1] / "04_sonuc" / "suzgec_gozlem.csv", usecols=["time_str"])
HAM = pd.read_csv(Path(__file__).resolve().parents[1] / "04_sonuc" / "hydrocron_tam.csv", usecols=["time"])


def tablo1(say):
    d = say["dis_bolge"]
    return pd.DataFrame([
        {"Veri seti": "SWOT LakeSP_D (Prior), Hydrocron API", "Sürüm/ürün": f"PLD {say['pld_surum']}",
         "Dönem": f"{GOZ['time_str'].min()[:10]} – {GOZ['time_str'].max()[:10]}", "Kullanım": "WSE ve alan; S, H0 bileşenleri",
         "Kayıt": f"{len(HAM)} kayıt, {say['suzgec']['n_tekil']} tekil geçerli"},  # süzgeçlerin kullandığı hydrocron_tam
        {"Veri seti": "SWOT Prior Lake Database", "Sürüm/ürün": say["pld_surum"], "Dönem": "—",
         "Kullanım": "Hazne kimliği ve poligonu", "Kayıt": f"{say['pld_hazne_sayisi']} hazne, {say['pld_kimlik_sayisi']} kimlik"},
        {"Veri seti": "Sentinel-2 MNDWI ve Dynamic World (GEE)", "Sürüm/ürün": "S2_SR_HARMONIZED (L2A); DYNAMICWORLD/V1", "Dönem": "SWOT dönemi, ± 5 gün",
         "Kullanım": "Optik alan; H1 bileşeni", "Kayıt": "günlük hazne alanı"},
        {"Veri seti": "ICESat-2 ATL13", "Sürüm/ürün": "v007", "Dönem": "SWOT dönemi, ± 1 gün",
         "Kullanım": "V1 ofseti; bağımsız göreli doğrulama", "Kayıt": f"{say['sekil4_atl13_eslesme']} eşleşme"},
        {"Veri seti": "USGS NWIS göl seviyesi (ABD)", "Sürüm/ürün": "günlük ortalama", "Dönem": say["sekil2_donem"],
         "Kullanım": "S bileşeninin mutlak doğrulaması (dış bölge)",
         "Kayıt": f"{d['n_gol_eslesen']} göl, {d['n_eslesme_q03']} eşleşme"},
    ])


def tablo2(say):
    p = pd.read_csv(SONUC / "pld_hazne.csv").groupby(["hazne", "ulke"], as_index=False).agg(
        lake_id=("lake_id", lambda s: "; ".join(str(x) for x in s)), alan_km2=("ref_area_km2", "sum"))
    # geçerli gözlemler (03_suzgec sonrası; ham hydrocron_tam'da -999 / no_data satırları da var)
    h = pd.read_csv(SONUC / "suzgec_gozlem.csv", usecols=["hazne", "quality_f"])
    q = h.groupby("hazne")["quality_f"].value_counts().unstack(fill_value=0).reindex(columns=[0, 1], fill_value=0)
    q.columns = ["q0", "q1"]
    s = pd.read_csv(SONUC / "suzgec_ozet.csv")[["hazne", "n"] + UYE]
    t = p.merge(q, left_on="hazne", right_index=True, how="left").merge(s, on="hazne", how="left")
    assert (t["q0"] == t["S0"]).all(), "S0 = resmî quality_f = 0 olmalı (03_suzgec)"
    t = t.sort_values("S0", ascending=False)  # Fig4/Fig6 ile aynı mantık: q0 bolluğu
    t["hazne"] = t["hazne"].map(lambda x: AD.get(x, x))
    t["alan_km2"] = t["alan_km2"].round(1)
    return t.rename(columns={"hazne": "Hazne", "ulke": "Ülke", "lake_id": "PLD kimliği", "alan_km2": "PLD alanı (km²)",
                             "n": "Geçerli gözlem"})


def tablo3(say):
    d = say["dis_bolge"]["ozet"]
    a = []
    for u in UYE:
        o = d[u]
        a.append({"Blok": "a) ABD USGS (mutlak)", "Üye": u, "n": f"{o['ubrmse_m']['n_gol']} göl",
                  "ubRMSE (m)": f"{o['ubrmse_m']['medyan']:.3f} [{o['ubrmse_m']['ga95'][0]:.3f}–{o['ubrmse_m']['ga95'][1]:.3f}]",
                  "Aylık Δh RMSE (m)": f"{o['rmse_dh_ay_m']['medyan']:.3f} [{o['rmse_dh_ay_m']['ga95'][0]:.3f}–{o['rmse_dh_ay_m']['ga95'][1]:.3f}]",
                  "P95 mutlak hata (m)": f"{o['p95_abs_m']['medyan']:.3f}", "Yanlılık (m)": "—",
                  "Tutma": f"{o['tutma_medyan']:.2f}"})
    b = pd.read_csv(SONUC / "bagimsiz_atl13.csv")  # 16_sekil4 ile aynı fark (SWOT − ATL13)
    rng = np.random.default_rng(42)
    for u in UYE:
        g = b[b["uye"] == u].groupby("hazne")["fark_m"]
        ub = g.apply(lambda v: np.sqrt(np.mean((v - v.mean()) ** 2)))[g.size() >= 3].to_numpy()
        assert abs(np.median(ub) - say["sekil4_ubrmse_medyan_m"][u]) < 1e-3, u
        bs = np.median(rng.choice(ub, (2000, len(ub))), axis=1)
        lo, hi = np.percentile(bs, [2.5, 97.5])
        a.append({"Blok": "b) Fırat–Dicle ATL13 (göreli, V0)", "Üye": u,
                  "n": f"{len(ub)} hazne, {say['sekil4_n_uye'][u]} eşleşme",
                  "ubRMSE (m)": f"{np.median(ub):.3f} [{lo:.3f}–{hi:.3f}]", "Aylık Δh RMSE (m)": "—", "P95 mutlak hata (m)": "—",
                  "Yanlılık (m)": f"{say['sekil4_yanlilik_medyan_m'][u]:+.3f}", "Tutma": "—"})
    ic = say["atl13d_ubrmse_medyan_m"]
    for u in UYE:
        a.append({"Blok": f"c) b + iç tutarlılık (keşif; {say['atl13d_dislanan']} ATL13 dışlandı)", "Üye": u, "n": "—",
                  "ubRMSE (m)": f"{ic['sonra'][u]:.3f} (önce {ic['once'][u]:.3f})", "Aylık Δh RMSE (m)": "—",
                  "P95 mutlak hata (m)": "—", "Yanlılık (m)": "—", "Tutma": "—"})
    return pd.DataFrame(a)


def md(df, baslik, dipnot):
    sut = list(df.columns)
    satir = ["| " + " | ".join(sut) + " |", "|" + "|".join("---" for _ in sut) + "|"]
    satir += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return f"**{baslik}**\n\n" + "\n".join(satir) + f"\n\n*{dipnot}*\n"


def main():
    say = json.load(open(SONUC / "sayilar.json"))
    t1, t2, t3 = tablo1(say), tablo2(say), tablo3(say)
    for i, t in enumerate([t1, t2, t3], 1):
        t.to_csv(SONUC / f"Tablo{i}.csv", index=False)
    metin = "# M001 — Tablolar (20_tablolar.py ile üretildi; elle düzenlenmez)\n\n" + "\n".join([
        md(t1, "Table 1. Datasets.", "WSE: su yüzeyi kotu. Dönem ve kayıt sayıları sayilar.json'dan."),
        md(t2, "Table 2. Reservoirs and SWOT observation counts by filter member.",
           "q0/q1: resmî quality_f sınıfı; S0 = q0. Sıra: S0 sayısına göre azalan (Fig4/Fig6 ile aynı)."),
        md(t3, "Table 3. Validation metrics.",
           "a) göl medyanı [bootstrap %95 GA]; b) hazne medyanı [hazneler üzerinden bootstrap %95 GA, tohum 42], hizalamasız; n < 3 olan hazne-üye dışarıda; c) ATL13 iç tutarlılık kuralı "
           f"(± {say['atl13d_pencere_gun']} gün, > {say['atl13d_esik_m']} m) — keşif, ana sonuç değişmez."),
    ])
    (SEKIL / "Tablolar.md").write_text(metin, encoding="utf-8")
    say.update({"tablo_sayisi": 3, "tablo2_q0_toplam": int(t2["q0"].sum()), "tablo2_q1_toplam": int(t2["q1"].sum()),
                "tablo2_S0_sifir_hazne": int((t2["S0"] == 0).sum())})
    json.dump(say, open(SONUC / "sayilar.json", "w"), ensure_ascii=False, indent=1)
    print(metin)
    print({k: v for k, v in say.items() if k.startswith("tablo")})


if __name__ == "__main__":
    main()
