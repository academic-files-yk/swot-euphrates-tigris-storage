"""
Makale şekilleri için ortak modül (HYDROL65986 R4'te geliştirildi, her makalede kullanılır).

İçerik:
  stil()                  dergi baskı ölçüsüne göre matplotlib ayarları (7–8 pt yazı, ince çizgi, sade eksen)
  TAM, BIR_SUTUN, MM      Elsevier ölçüleri: tam genişlik 165 mm (≈190 mm'ye kadar), tek sütun 90 mm
  baslik(ax, "a", "...")  sola yaslı "(a) ..." panel başlığı
  denetle(fig, ad)        üst üste binen yazıları ve tuvalden taşan yazıları raporlar (liste döner)
  kaydet(fig, ad, klasor) denetler, sonra vektör PDF + 600 dpi PNG + 600 dpi TIFF (LZW) kaydeder
  dpi_raporu(klasor)      klasördeki tüm PNG/TIFF dosyalarının piksel, dpi ve baskı boyutunu yazar

Komut satırı:  python sekil_kalite.py dpi <klasör>
Not: Otomatik denetim yalnız yazı çakışmasını yakalar. Her şekil kaydedildikten sonra PNG mutlaka açılıp
"dışarıdan bir gözle" incelenir.
"""
import os
import sys

import matplotlib

MM = 1 / 25.4
TAM = 165 * MM
BIR_SUTUN = 90 * MM
INK, INK2, GRID = "#1a1a1a", "#555555", "#e3e3e3"
# Renk körlüğüne dayanıklı, akademik kategorik palet (en fazla 6–8 kategori; daha fazlası küçük çoklu panel)
PALET = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#7a7974", "#6b4fbb", "#8c564b"]


def stil():
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 7.5,
        "axes.titlesize": 8, "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
        "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "axes.linewidth": 0.6,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "axes.spines.top": False, "axes.spines.right": False, "grid.color": GRID, "grid.linewidth": 0.5,
        "legend.frameon": False, "savefig.facecolor": "white", "pdf.fonttype": 42, "ps.fonttype": 42,
    })


def baslik(ax, harf, metin):
    ax.set_title(f"({harf}) {metin}", loc="left", fontsize=8, color=INK, pad=4)


def denetle(fig, ad):
    """Üst üste binen ve tuvalden taşan yazıları bulur; görünmeyen tick etiketlerini atlar."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    W, H = fig.bbox.width, fig.bbox.height
    gizli = set()
    for ax in fig.axes:
        for axis, lim in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
            lo, hi = min(lim), max(lim)
            for tick in axis.get_major_ticks():
                if not lo - 1e-9 <= tick.get_loc() <= hi + 1e-9:
                    gizli.update({id(tick.label1), id(tick.label2)})
    yazilar = [t for t in fig.findobj(matplotlib.text.Text) if t.get_visible() and t.get_text().strip()
               and id(t) not in gizli and t.get_window_extent(r).width > 0]
    kutular = [(t, t.get_window_extent(r).padded(-0.5)) for t in yazilar]
    sorun = []
    for t, b in kutular:
        if b.x0 < -1 or b.y0 < -1 or b.x1 > W + 1 or b.y1 > H + 1:
            sorun.append(f"tuvalden taşıyor: '{t.get_text()[:30]}'")
    for i in range(len(kutular)):
        for j in range(i + 1, len(kutular)):
            if kutular[i][1].overlaps(kutular[j][1]):
                sorun.append(f"çakışma: '{kutular[i][0].get_text()[:25]}' <-> '{kutular[j][0].get_text()[:25]}'")
    print(f"{ad}: {len(yazilar)} yazı öğesi, {'sorun yok' if not sorun else str(len(sorun)) + ' sorun'}")
    for s in sorun:
        print("   ", s)
    return sorun


def kaydet(fig, ad, klasor):
    import matplotlib.pyplot as plt
    from PIL import Image
    denetle(fig, ad)
    os.makedirs(klasor, exist_ok=True)
    fig.savefig(os.path.join(klasor, f"{ad}.pdf"))
    png = os.path.join(klasor, f"{ad}.png")
    fig.savefig(png, dpi=600)
    Image.open(png).convert("RGB").save(os.path.join(klasor, f"{ad}.tif"), dpi=(600, 600), compression="tiff_lzw")
    plt.close(fig)


def dpi_raporu(klasor):
    from PIL import Image
    for f in sorted(os.listdir(klasor)):
        if f.lower().endswith((".png", ".tif", ".tiff", ".jpg", ".jpeg")):
            im = Image.open(os.path.join(klasor, f))
            dpi = round((im.info.get("dpi") or (0, 0))[0])
            boyut = f"{im.size[0] / dpi * 25.4:.0f} × {im.size[1] / dpi * 25.4:.0f} mm" if dpi else "dpi bilgisi yok!"
            uyari = "" if dpi >= 600 else "   <-- 600 dpi'nin altında"
            print(f"{f:40s} {im.size[0]:5d} × {im.size[1]:5d} px  {dpi:4d} dpi  {boyut}{uyari}")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "dpi":
        dpi_raporu(sys.argv[2])
    else:
        print(__doc__)
