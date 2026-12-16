"""M001 — Şekil 1: çalışma alanı (10 hazne, ülke sınırları) + SWOT gözlem kapsamı (süzgeç başına gözlem sayısı).
Girdi: 04_sonuc/pld_hazne.geojson, pld_hazne.csv, suzgec_ozet.csv. Sınır: ABD Dışişleri LSIB 2017 sade
(GEE `USDOS/LSIB_SIMPLE/2017`; ilk çalıştırmada 04_sonuc/sinir_lsib.geojson önbelleğine yazılır).
Çıktı: 05_sekiller/Fig1.{pdf,png,tif}; sayilar.json 'sekil1_*'."""
import json
import os
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parents[1]
SONUC, SEKIL = KOK / "04_sonuc", KOK / "05_sekiller"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sekil_kalite import BIR_SUTUN, INK, INK2, MM, PALET, TAM, baslik, kaydet, stil  # noqa: E402

SINIR = SONUC / "sinir_lsib.geojson"
KUTU = (35.5, 32.0, 46.5, 41.0)  # lon0, lat0, lon1, lat1
ULKE_AD = {"TR": "Türkiye", "SY": "Syria", "IQ": "Iraq"}
FIPS = {"TU": "TR", "SY": "SY", "IZ": "IQ", "IR": "IR", "JO": "JO", "SA": "SA", "LE": "LB", "AM": "AM",
        "GG": "GE", "AJ": "AZ", "IS": "IL", "CY": "CY"}
ETIKET = {"Keban": "Keban", "Karakaya": "Karakaya", "Ataturk": "Atatürk", "Birecik": "Birecik", "Ilisu": "Ilısu",
          "Tisrin": "Tishrin", "Tabka_Esad": "Tabqa (Assad)", "Musul": "Mosul", "Haditha": "Haditha",
          "Tharthar": "Tharthar"}


def sinir_getir():
    if SINIR.exists():
        return gpd.read_file(SINIR)
    import ee
    proje = os.environ.get("GEE_PROJECT") or next(
        s.split("=", 1)[1].strip().strip("\"'") for s in open(os.path.expanduser("~/.config/gozlemevi/anahtarlar.env"))
        if s.startswith("GEE_PROJECT="))
    ee.Initialize(project=proje)
    kutu = ee.Geometry.Rectangle(list(KUTU))
    fc = (ee.FeatureCollection("USDOS/LSIB_SIMPLE/2017").filter(ee.Filter.inList("country_co", list(FIPS)))
          .map(lambda f: f.setGeometry(f.geometry().intersection(kutu, 100).simplify(500))))
    g = gpd.GeoDataFrame.from_features(fc.getInfo()["features"], crs="EPSG:4326")
    g["ulke"] = g["country_co"].map(FIPS)
    g[["ulke", "country_na", "geometry"]].to_file(SINIR, driver="GeoJSON")
    return gpd.read_file(SINIR)


def olcek_cubugu(ax, lon, lat, km):
    dlon = km / (111.32 * np.cos(np.radians(lat)))
    ax.plot([lon, lon + dlon], [lat, lat], color=INK, lw=1.2, solid_capstyle="butt")
    ax.text(lon + dlon / 2, lat + 0.12, f"{km} km", ha="center", va="bottom", fontsize=6.5, color=INK)


def main():
    stil()
    sinir = sinir_getir()
    hz = gpd.read_file(SONUC / "pld_hazne.geojson").merge(pd.read_csv(SONUC / "pld_hazne.csv")[["hazne", "ulke"]])
    oz = pd.read_csv(SONUC / "suzgec_ozet.csv").set_index("hazne")
    merk = hz.to_crs(3857).centroid.to_crs(4326)
    hz["lon"], hz["lat"] = merk.x, merk.y

    fig = plt.figure(figsize=(TAM, 82 * MM))
    ax = fig.add_axes([0.05, 0.10, 0.52, 0.82])
    gri = {"TR": "#d9d9d9", "SY": "#ececec", "IQ": "#c4c4c4"}
    for _, r in sinir.iterrows():
        gpd.GeoSeries([r.geometry]).plot(ax=ax, color=gri.get(r.ulke, "#f7f7f7"), edgecolor=INK2, lw=0.4)
    hz.plot(ax=ax, color=INK, edgecolor=INK, lw=0.3)
    isaret = {"TR": "o", "SY": "s", "IQ": "^"}
    kaydir = {"Keban": (0.15, 0.25), "Karakaya": (-0.15, -0.45), "Ataturk": (-0.35, -0.55), "Birecik": (-1.55, -0.15),
              "Ilisu": (0.2, 0.25), "Tisrin": (-1.45, -0.05), "Tabka_Esad": (-2.0, -0.45), "Musul": (0.25, 0.1),
              "Haditha": (-1.25, 0.25), "Tharthar": (0.3, -0.25)}
    for _, r in hz.iterrows():
        ax.plot(r.lon, r.lat, isaret[r.ulke], ms=4.5, mfc="white", mec=INK, mew=0.8)
        dx, dy = kaydir[r.hazne]
        ax.text(r.lon + dx, r.lat + dy, ETIKET[r.hazne], fontsize=6.5, color=INK)
    for k, (x, y) in {"TR": (36.2, 39.9), "SY": (37.2, 34.6), "IQ": (42.8, 33.0)}.items():
        ax.text(x, y, ULKE_AD[k], fontsize=7.5, color=INK2, style="italic")
    ax.set_xlim(KUTU[0], KUTU[2])
    ax.set_ylim(KUTU[1], KUTU[3])
    ax.set_aspect(1 / np.cos(np.radians(36.5)))
    ax.set_xticks(range(36, 47, 2))
    ax.set_yticks(range(32, 42, 2))
    ax.set_xticklabels([f"{v}°E" for v in range(36, 47, 2)])
    ax.set_yticklabels([f"{v}°N" for v in range(32, 42, 2)])
    for s in ("top", "right"):
        ax.spines[s].set_visible(True)
    olcek_cubugu(ax, 43.6, 32.45, 200)
    ax.plot([], [], "o", mfc="white", mec=INK, label="Türkiye")
    ax.plot([], [], "s", mfc="white", mec=INK, label="Syria")
    ax.plot([], [], "^", mfc="white", mec=INK, label="Iraq")
    ax.set_xlabel(""); ax.set_ylabel("")
    ax.legend(loc="lower left", fontsize=6.5, handletextpad=0.3, borderaxespad=0.3)
    baslik(ax, "a", "Reservoirs and national boundaries")

    ax2 = fig.add_axes([0.70, 0.10, 0.28, 0.82])
    sira = oz.loc[[h for h in ETIKET]].iloc[::-1]
    y = np.arange(len(sira))
    sz = ["S0", "S1", "S2", "S3"]
    ad = {"S0": "S0 official", "S1": "S1 q0+q1, 5-MAD", "S2": "S2* q0+q1, 10–60 km", "S3": "S3 HALF"}
    h = 0.2
    for i, s in enumerate(sz):
        ax2.barh(y + (1.5 - i) * h, sira[s], height=h, color=PALET[i], label=ad[s], lw=0)
    ax2.set_yticks(y)
    ax2.set_yticklabels([ETIKET[i] for i in sira.index])
    ax2.set_xlabel("Retained LakeSP observations (n)")
    ax2.set_ylim(-0.6, len(sira) - 0.4)
    ax2.grid(axis="x")
    ax2.set_axisbelow(True)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=2, fontsize=6.3, columnspacing=0.8,
               handlelength=1.0)
    baslik(ax2, "b", "SWOT coverage by filter")
    fig.subplots_adjust(bottom=0.2)
    ax2.set_position([0.70, 0.22, 0.28, 0.70])
    kaydet(fig, "Fig1", SEKIL)

    say = json.load(open(SONUC / "sayilar.json"))
    say.update({"sekil1_toplam_gozlem": int(oz["n"].sum()), "sekil1_S0_toplam": int(oz["S0"].sum()),
                "sekil1_S0_sifir_hazne": int((oz["S0"] == 0).sum())})
    json.dump(say, open(SONUC / "sayilar.json", "w"), ensure_ascii=False, indent=1)
    print("Fig1 tamam; hazne", len(hz), "toplam gözlem", int(oz["n"].sum()))


if __name__ == "__main__":
    main()
