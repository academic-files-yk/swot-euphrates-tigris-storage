"""M001 — Şekil 4: Fırat–Dicle'de bağımsız ürün (ICESat-2 ATL13 v007) ↔ SWOT WSE, süzgeç üyesi başına (V0, hizalama yok).
(a) Hazne × S üyesi fark dağılımı SWOT − ATL13 (PLD v203 poligonu içinde, ± 1 gün; 07_hizalama.py ile aynı eşleşme), symlog eksen.
(b) Hazne × S üyesi ubRMSE (yanlılık çıkarılmış) ve n; n < 3 boş. Hazne sırası q0 (S0) oranına göre (Fig6 ile aynı mantık).
Hydroweb.next göl serileri (5 hazne) yalnız ekte/tabloda; bu şekil ATL13 ile sınırlı (eşleşme ± 1 gün tanımlı tek ürün).
Girdi: 04_sonuc/suzgec_gozlem.csv, suzgec_ozet.csv, veri_dis/atl13_swot_matchups_pld203.json.
Çıktı: 05_sekiller/Fig4.*; 04_sonuc/bagimsiz_atl13.csv; sayilar.json 'sekil4_*'."""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parents[1]
SONUC, SEKIL = KOK / "04_sonuc", KOK / "05_sekiller"
ATL13 = KOK / "veri_dis" / "atl13_swot_matchups_pld203.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sekil_kalite import INK, INK2, MM, PALET, TAM, baslik, kaydet, stil  # noqa: E402

UYE = ["S0", "S1", "S2", "S3"]
UYE_AD = {"S0": "S0", "S1": "S1", "S2": "S2*", "S3": "S3 (HALF)"}
# eksen etiketleri İngilizce/diyakritikli (Fig6 ile aynı sözlük)
ETIKET = {"Keban": "Keban", "Karakaya": "Karakaya", "Ataturk": "Atatürk", "Birecik": "Birecik", "Ilisu": "Ilısu",
          "Tisrin": "Tishrin", "Tabka_Esad": "Tabqa", "Musul": "Mosul", "Haditha": "Haditha", "Tharthar": "Tharthar"}
N_MIN = 3


def eslesme():
    s = pd.read_csv(SONUC / "suzgec_gozlem.csv")
    s["anahtar"] = s["time_str"].str[:19]
    e = pd.DataFrame([dict(r, hazne=hz) for hz, rs in json.loads(ATL13.read_text())["eslesme"].items() for r in rs])
    e["anahtar"] = e["swot_zaman"].str[:19]
    _es = pd.read_csv(SONUC / "tisrin_zaman_esleme.csv").set_index("diger_zaman")["tutulan_zaman"]  # Tişrin birleşik kayıt
    e["anahtar"] = e["anahtar"].map(_es).fillna(e["anahtar"])
    g = s.drop_duplicates(["hazne", "anahtar"])  # Tişrin iki PLD kimliği (07_hizalama ile aynı)
    m = e.merge(g, on=["hazne", "anahtar"], how="inner", validate="many_to_one")
    satir = []
    for u in UYE:
        mu = m[m[u].astype(bool)]
        wse = mu["wse_adj_S3"] if u == "S3" else mu["wse"]
        satir.append(pd.DataFrame({"hazne": mu["hazne"], "uye": u, "fark_m": (wse - mu["atl13_medyan_iyi"]).round(3)}))
    return pd.concat(satir, ignore_index=True), len(e), len(m)


def main():
    stil()
    f, n_e, n_m = eslesme()
    f.to_csv(SONUC / "bagimsiz_atl13.csv", index=False)
    oz = pd.read_csv(SONUC / "suzgec_ozet.csv").set_index("hazne")
    sira = oz["S0_oran"].sort_values(ascending=False).index.tolist()

    t = f.groupby(["hazne", "uye"])["fark_m"].agg(
        n="size", yanlilik="median", ub=lambda v: float(np.sqrt(np.mean((v - v.mean()) ** 2))))
    t = t.reindex(pd.MultiIndex.from_product([sira, UYE], names=["hazne", "uye"]))

    fig, (a, b) = plt.subplots(1, 2, figsize=(TAM, 70 * MM), gridspec_kw=dict(width_ratios=[1.9, 1]))
    rng = np.random.default_rng(4)
    for i, hz in enumerate(sira):
        for j, u in enumerate(UYE):
            v = f.loc[(f.hazne == hz) & (f.uye == u), "fark_m"].to_numpy()
            if not len(v):
                continue
            x = i + (j - 1.5) * 0.2
            a.scatter(x + rng.uniform(-0.05, 0.05, len(v)), v, s=4, color=PALET[j], alpha=0.7, lw=0, zorder=3,
                      label=UYE_AD[u] if i == 0 else None)
            if len(v) >= N_MIN:
                a.plot([x - 0.08, x + 0.08], [np.median(v)] * 2, color=INK, lw=0.9, zorder=4)
    a.axhline(0, color=INK2, lw=0.5)
    a.set_yscale("symlog", linthresh=0.5, linscale=1.0)
    a.set_yticks([-20, -5, -1, 0, 1, 5, 30])
    a.set_yticklabels(["−20", "−5", "−1", "0", "1", "5", "30"])
    a.set_ylim(-30, 600)  # üst boşluk gösterge için; Haditha/Tharthar ~30 m farkları kırpılmaz
    a.set_xticks(range(len(sira)))
    a.set_xticklabels([f"{ETIKET.get(hz, hz)} ({oz.loc[hz, 'S0_oran']:.2f})" for hz in sira], fontsize=5.8,
                      rotation=35, ha="right", rotation_mode="anchor")
    a.set_xlim(-0.6, len(sira) - 0.4)
    a.set_ylabel("SWOT − ATL13 WSE (m)")
    a.set_xlabel("Reservoir (q0 share), ordered by q0 share", fontsize=6)
    a.legend(loc="upper left", fontsize=5.8, frameon=False, ncol=4, handletextpad=0.2, columnspacing=0.8,
             markerscale=2.2, bbox_to_anchor=(0, 1.0))
    baslik(a, "a", "Matched SWOT − ICESat-2 ATL13 (± 1 day, PLD v203)")

    ub = t["ub"].where(t["n"] >= N_MIN).unstack("uye").loc[sira, UYE]
    nn = t["n"].fillna(0).unstack("uye").loc[sira, UYE]
    im = b.imshow(np.log10(ub.to_numpy(dtype=float)), cmap="Greys", vmin=-1.5, vmax=1.0, aspect="auto")
    for i in range(len(sira)):
        for j in range(len(UYE)):
            u = ub.iat[i, j]
            if np.isnan(u):
                b.text(j, i, "–", ha="center", va="center", fontsize=5.5, color=INK2)
                continue
            koyu = np.log10(u) > -0.2
            renk = "white" if koyu else INK  # değer ve n ayrı satırlarda, çakışmasız
            b.text(j, i - 0.17, f"{u:.2f}", ha="center", va="center", fontsize=4.8, color=renk)
            b.text(j, i + 0.22, f"({int(nn.iat[i, j])})", ha="center", va="center", fontsize=4.0, color=renk)
    b.set_xticks(range(len(UYE)))
    b.set_xticklabels(["S0", "S1", "S2*", "S3"])
    b.set_yticks(range(len(sira)))
    b.set_yticklabels([ETIKET.get(hz, hz) for hz in sira], fontsize=5.8)
    cb = fig.colorbar(im, ax=b, fraction=0.06, pad=0.03)
    cb.set_ticks([-1, 0, 1])
    cb.set_ticklabels(["0.1", "1", "10"])
    cb.set_label("ubRMSE (m)", fontsize=6)
    cb.ax.tick_params(labelsize=5.5)
    baslik(b, "b", "ubRMSE (m) and n")
    fig.subplots_adjust(left=0.08, right=0.92, top=0.88, bottom=0.27, wspace=0.3)
    kaydet(fig, "Fig4", SEKIL)

    say = json.load(open(SONUC / "sayilar.json"))
    tt = t.dropna(subset=["n"])
    tt = tt[tt["n"] >= N_MIN]  # n ve yanlılık da ubRMSE ile aynı n ≥ 3 kuralıyla
    say.update({
        "sekil4_atl13_eslesme": int(n_e), "sekil4_suzgec_bulunan": int(n_m),
        "sekil4_n_uye": {u: int(tt.xs(u, level="uye")["n"].sum()) for u in UYE},
        "sekil4_n_uye_tum": {u: int((f.uye == u).sum()) for u in UYE},
        "sekil4_ubrmse_medyan_m": {u: round(float(ub[u].median()), 3) for u in UYE},
        "sekil4_yanlilik_medyan_m": {u: round(float(tt.xs(u, level="uye")["yanlilik"].median()), 3) for u in UYE},
        "sekil4_hazne_ub_lt_0_3": {u: int((ub[u] < 0.3).sum()) for u in UYE},
    })
    json.dump(say, open(SONUC / "sayilar.json", "w"), ensure_ascii=False, indent=1)
    print("eşleşme", n_e, "| süzgeçte bulunan", n_m)
    print(t.round(3).to_string())
    print({k: v for k, v in say.items() if k.startswith("sekil4_")})


if __name__ == "__main__":
    main()
