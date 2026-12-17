"""M001 — 19_atl13_tutarlilik.py: Fig4 / V1 için referans tarafı duyarlılığı (KEŞİF; ön kayıt eşleşme kuralı değişmez).
Kural (SWOT'tan bağımsız): bir ATL13 eşleşmesi, aynı haznenin ± 45 gün içindeki ATL13 eşleşmelerinin (kendisi dahil, ≥ 3)
medyanından > 3 m sapıyorsa 'iç tutarsız' sayılır (poligon içinde ayrı/üst kotta su yüzeyi örneklenmesi; Keban teşhisi
2026-12-11). Pencerede < 3 nokta varsa denetlenemez ve tutulur. (İlk sürüm 'kendisi hariç, ≥ 1 komşu' idi: iki noktalı
pencerede ikisini birden dışlıyordu → 2026-12-12 düzeltildi, ANALIZ_GUNLUGU.) Çıktı: hazne × S üyesi ubRMSE ve medyan fark önce/sonra; zincir ofseti
(07_hizalama mantığı: hazne × zincir medyan SWOT − ATL13) önce/sonra.
Girdi: 04_sonuc/suzgec_gozlem.csv, veri_dis/atl13_swot_matchups_pld203.json.
Çıktı: 04_sonuc/atl13_tutarlilik.csv, atl13_tutarlilik_dislanan.csv; sayilar.json 'atl13d_*'."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parents[1]
SONUC = KOK / "04_sonuc"
ATL13 = KOK / "veri_dis" / "atl13_swot_matchups_pld203.json"
UYE = ["S0", "S1", "S2", "S3"]
PENCERE_GUN, ESIK_M, N_MIN = 45, 3.0, 3


def ic_tutarsiz(e):
    t = pd.to_datetime(e["atl13_zaman"])
    bayrak, komsu_medyan = [], []
    for i in e.index:
        m = (e["hazne"] == e.at[i, "hazne"]) & ((t - t[i]).abs() <= pd.Timedelta(days=PENCERE_GUN))
        if m.sum() < N_MIN:  # kendisi dahil < 3 nokta: hangisinin aykırı olduğu ayırt edilemez → tutulur
            bayrak.append(False)
            komsu_medyan.append(np.nan)
            continue
        med = float(e.loc[m, "atl13_medyan_iyi"].median())
        komsu_medyan.append(med)
        bayrak.append(abs(e.at[i, "atl13_medyan_iyi"] - med) > ESIK_M)
    return np.array(bayrak), np.array(komsu_medyan)


def ozet(m):
    satir = []
    for (hz, u), g in m.groupby(["hazne", "uye"]):
        v = g["fark_swot_eksi_atl13"]
        satir.append({"hazne": hz, "uye": u, "n": len(v), "medyan_m": float(v.median()),
                      "ub_m": float(np.sqrt(np.mean((v - v.mean()) ** 2))) if len(v) >= N_MIN else np.nan})
    return pd.DataFrame(satir).set_index(["hazne", "uye"])


def main():
    e = pd.DataFrame([dict(r, hazne=hz) for hz, rs in json.loads(ATL13.read_text())["eslesme"].items() for r in rs])
    e["ic_tutarsiz"], e["komsu_medyan_m"] = ic_tutarsiz(e)
    e["anahtar"] = e["swot_zaman"].str[:19]
    _es = pd.read_csv(SONUC / "tisrin_zaman_esleme.csv").set_index("diger_zaman")["tutulan_zaman"]  # Tişrin birleşik kayıt
    e["anahtar"] = e["anahtar"].map(_es).fillna(e["anahtar"])
    s = pd.read_csv(SONUC / "suzgec_gozlem.csv")
    s["anahtar"] = s["time_str"].str[:19]
    s["zincir"] = np.where(s["crid"] == "PGD0", "PGD", "PID")
    g = s.drop_duplicates(["hazne", "anahtar"])  # Tişrin iki PLD kimliği (07/16 ile aynı)
    m0 = e.merge(g, on=["hazne", "anahtar"], how="inner", validate="many_to_one")
    uzun = []
    for u in UYE:
        mu = m0[m0[u].astype(bool)]
        wse = mu["wse_adj_S3"] if u == "S3" else mu["wse"]
        uzun.append(pd.DataFrame({"hazne": mu["hazne"], "uye": u, "zincir": mu["zincir"], "ic_tutarsiz": mu["ic_tutarsiz"],
                                  "fark_swot_eksi_atl13": (wse - mu["atl13_medyan_iyi"]).to_numpy()}))
    f = pd.concat(uzun, ignore_index=True)
    # işaret sınaması: 16_sekil4 ile aynı fark (bagimsiz_atl13.csv)
    ref = pd.read_csv(SONUC / "bagimsiz_atl13.csv")
    assert np.allclose(np.sort(ref["fark_m"].to_numpy()), np.sort(f["fark_swot_eksi_atl13"].round(3).to_numpy()), atol=1e-3)

    once, sonra = ozet(f), ozet(f[~f["ic_tutarsiz"]])
    t = once.add_suffix("_once").join(sonra.add_suffix("_sonra"))
    t["ub_degisim_m"] = t["ub_m_sonra"] - t["ub_m_once"]
    t.round(3).to_csv(SONUC / "atl13_tutarlilik.csv")
    dis = e.loc[e["ic_tutarsiz"], ["hazne", "atl13_zaman", "swot_zaman", "atl13_medyan_iyi", "komsu_medyan_m", "swot_wse",
                                   "atl13_iqr_iyi"]]
    dis.to_csv(SONUC / "atl13_tutarlilik_dislanan.csv", index=False)

    of = {}
    for etiket, ff in [("once", f), ("sonra", f[~f["ic_tutarsiz"]])]:
        o = ff.groupby(["uye", "hazne", "zincir"])["fark_swot_eksi_atl13"].agg(["size", "median"])
        of[etiket] = o[o["size"] >= N_MIN]["median"]
    ofs = pd.concat(of, axis=1)
    ofs["degisim_m"] = ofs["sonra"] - ofs["once"]

    print("ATL13 eşleşme", len(e), "| iç tutarsız", int(e["ic_tutarsiz"].sum()))
    print(dis.to_string(index=False))
    print(t.round(3).to_string())
    print(ofs.round(3).to_string())
    ub_med = {k: {u: round(float(t.xs(u, level="uye")[f"ub_m_{k}"].median()), 3) for u in UYE} for k in ["once", "sonra"]}
    say = json.load(open(SONUC / "sayilar.json"))
    say.update({
        "atl13d_pencere_gun": PENCERE_GUN, "atl13d_esik_m": ESIK_M, "atl13d_eslesme": int(len(e)),
        "atl13d_dislanan": int(e["ic_tutarsiz"].sum()),
        "atl13d_dislanan_hazne": {k: int(v) for k, v in e.loc[e["ic_tutarsiz"], "hazne"].value_counts().items()},
        "atl13d_keban_ub_m": {u: [round(float(t.loc[("Keban", u), "ub_m_once"]), 3),
                                   round(float(t.loc[("Keban", u), "ub_m_sonra"]), 3)] for u in UYE},
        "atl13d_ubrmse_medyan_m": ub_med,
        "atl13d_ofset_max_degisim_m": round(float(ofs["degisim_m"].abs().max()), 3),
    })
    json.dump(say, open(SONUC / "sayilar.json", "w"), ensure_ascii=False, indent=1)
    print({k: v for k, v in say.items() if k.startswith("atl13d_")})


if __name__ == "__main__":
    main()
