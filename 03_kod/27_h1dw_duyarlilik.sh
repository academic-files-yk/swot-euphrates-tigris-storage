#!/usr/bin/env bash
# Sensitivity: Dynamic World instead of Sentinel-2 MNDWI water area in the H1 hypsometry.
# The main results are not modified: the repository is copied to a temporary directory and the chain is rerun there.
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"; PY="${PY:-python3}"
cp -R "$R/03_kod" "$R/04_sonuc" "$R/veri_dis" "$T/"; mkdir -p "$T/05_sekiller"; cd "$T"
sed -i.bak 's/h1c = h1c\[h1c\["yontem"\] == "H1"\]/h1c = h1c[h1c["yontem"] == "H1DW"]/' 03_kod/09_topluluk.py
"$PY" 03_kod/09_topluluk.py >/dev/null; "$PY" 03_kod/10_yillik.py >/dev/null
cp 04_sonuc/topluluk_pay.csv "$R/04_sonuc/h1dw_duyarlilik_pay.csv"; cp 04_sonuc/yillik_H3.csv "$R/04_sonuc/h1dw_duyarlilik_H3.csv"
echo "done: 04_sonuc/h1dw_duyarlilik_*.csv"
