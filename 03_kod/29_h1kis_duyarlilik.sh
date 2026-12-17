#!/usr/bin/env bash
# Sensitivity: H1 hypsometry curves fitted without the December-March optical scenes (snow and ice, SCL class 11, are not masked).
# The main results are not modified: the repository is copied to a temporary directory and the chain is rerun there.
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"; PY="${PY:-python3}"
cp -R "$R/03_kod" "$R/04_sonuc" "$R/veri_dis" "$T/"; mkdir -p "$T/05_sekiller"; cd "$T"
"$PY" - 03_kod/09_topluluk.py <<'P'
import sys; from pathlib import Path
p = Path(sys.argv[1]); a = 'h1c = h1c[h1c["yontem"] == "H1"]'
b = 'h1c = h1c[(h1c["yontem"] == "H1") & ~pd.to_datetime(h1c["gun_optik"]).dt.month.isin([12, 1, 2, 3])]'
t = p.read_text(); assert a in t; p.write_text(t.replace(a, b))
P
"$PY" 03_kod/09_topluluk.py >/dev/null
"$PY" 03_kod/10_yillik.py >/dev/null
cp 04_sonuc/topluluk_pay.csv "$R/04_sonuc/h1kis_duyarlilik_pay.csv"; cp 04_sonuc/yillik_H3.csv "$R/04_sonuc/h1kis_duyarlilik_H3.csv"
echo "done: 04_sonuc/h1kis_duyarlilik_*.csv"
