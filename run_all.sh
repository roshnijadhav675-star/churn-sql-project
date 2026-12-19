#!/usr/bin/env bash
# Rebuild everything from the raw CSV: database -> SQL results -> charts -> model.
set -euo pipefail
cd "$(dirname "$0")"

python src/build_database.py
python src/make_charts.py
python src/train_model.py
echo "Done. See outputs/ for tables and figures, models/ for the trained model."
