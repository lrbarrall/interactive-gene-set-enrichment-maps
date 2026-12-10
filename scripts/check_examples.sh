#!/usr/bin/env bash
set -euo pipefail
out=${1:?Usage: bash scripts/check_examples.sh NEW_OUTPUT_DIRECTORY R_LIBRARY [REHEAT_GO_TSV]}
rlib=${2:?Provide the R library directory}
mkdir "$out"
toy=examples/make_your_own_map
unequal=tests/fixtures/unequal_ora
python -m build_interactive_enrichment_map build --query "$toy/query.txt" --background "$toy/background.txt" \
  --sets "$toy/sets.tsv" --config "$toy/config.json" --r-library "$rlib" --study "Synthetic ORA" --out "$out/ora" | tee "$out/ora-cli.log"
python -m build_interactive_enrichment_map build --query "$unequal/query.txt" --background "$unequal/background.txt" \
  --sets "$unequal/sets.tsv" --config "$unequal/config.json" --r-library "$rlib" --study "Unequal-P ORA" --out "$out/unequal" | tee "$out/unequal-cli.log"
python tests/check_ora.py "$unequal" "$out/unequal" | tee "$out/ora-cross-check.tsv"

builder=scripts/gsea/build_map.py
caudate=examples/caudate/gsea_results.tsv
python "$builder" --results "$caudate" --out "$out/caudate" \
  --study "BrainSeq caudate | GO and Reactome GSEA" --reference https://doi.org/10.1038/s41593-022-01182-7 \
  --positive "higher in schizophrenia" --negative "lower in schizophrenia" \
  --input-note "GO and Reactome rows are shown. Adjusted P values use the original 6,015-test family."

reheat="$out/reheat.tsv"
if [[ $# -ge 3 ]]; then
  cp "$3" "$reheat"
else
curl -fLsS https://raw.githubusercontent.com/saezlab/reheat/3af79e23d1ce4245f5fa6c2baf13b1a57d37e0d8/data/GSEA_results.rds -o "$out/GSEA_results.rds"
python - "$out/GSEA_results.rds" <<'PY'
import hashlib, sys
from pathlib import Path
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest() == "f686de70fa1165c72722a30a1905e7e0be8ee86f8b86919fb7094ddaae52322f"
PY
Rscript --vanilla examples/published_gsea/prepare_reheat.R "$out/GSEA_results.rds" "$out/reheat.tsv"
fi
python "$builder" --results "$reheat" --out "$out/reheat" \
  --study "Human end-stage heart failure | ReHeaT GO GSEA" --reference https://doi.org/10.1161/JAHA.120.019667 \
  --positive "higher in failing hearts" --negative "lower in failing hearts" \
  --input-note "GO rows are shown. Adjusted P values use the original 5,998-test family."
python "$builder" --results "$reheat" --out "$out/reheat-overlap" \
  --study "ReHeaT overlap verification" --similarity overlap
python scripts/threshold_sweep.py --caudate "$caudate" --reheat "$reheat" --out "$out/jaccard_sweep.tsv"
cmp evaluation/jaccard_sweep.tsv "$out/jaccard_sweep.tsv"
python tests/check_view_data.py "$out" "$caudate"
python scripts/audit_display_sensitivity.py --caudate "$caudate" --reheat "$reheat" \
  --demo-root "$out" --out "$out/display_sensitivity.tsv"
cmp evaluation/display_sensitivity.tsv "$out/display_sensitivity.tsv"
