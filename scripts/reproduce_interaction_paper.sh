#!/usr/bin/env bash
# Rebuild the hazard-interaction paper from the retained results.
#   scripts/reproduce_interaction_paper.sh          check, re-analyse, rebuild tables and PDF (minutes)
#   scripts/reproduce_interaction_paper.sh --full   also rerun every world (about 15 minutes on two cores)
# Needs: pip install -e ".[dev]" and, for the PDF, latexmk with IEEEtran, pgfplots and amsthm.
# The Gazebo episodes need Gazebo Harmonic with its Python bindings; see research_experiments/interaction/README.md.
set -euo pipefail
cd "$(dirname "$0")/.."
retained=results/hazard_interaction
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

python -m pytest -q tests/test_hazard_interaction.py tests/test_hazard_interaction_paper.py

if [ "${1:-}" = "--full" ]; then
  python research_experiments/interaction/study.py --split final --out "$work/rerun"
else
  cp -r "$retained" "$work/rerun"
  python research_experiments/interaction/study.py --analyse-only --out "$work/rerun"
fi
python - "$retained/summary.json" "$work/rerun/summary.json" <<'PY'
import json, sys
old, new = (json.load(open(path))["results"] for path in sys.argv[1:])
for part in ("primary", "checks", "suite96", "buildings", "maps", "learned", "drawn_closures"):
    def same(a, b):
        if isinstance(a, dict):
            return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
        if isinstance(a, list):
            return len(a) == len(b) and all(map(same, a, b))
        return abs(a - b) < 1e-9 if isinstance(a, float) else a == b
    if not same(old[part], new[part]):
        sys.exit(f"{part}: the rerun differs from the retained results")
print("statistics reproduced (timings are machine-specific and not compared)")
PY

python paper/hazard_interaction/make_assets.py --check
if command -v latexmk >/dev/null; then
  (cd paper/hazard_interaction && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex)
else
  echo "latexmk is not installed; the PDF was not built"
fi
