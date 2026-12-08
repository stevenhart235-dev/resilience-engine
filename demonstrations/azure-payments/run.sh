#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p reports
for s in instance zone database shared region delayed; do
  groups=(); contexts=()
  for c in a b c; do
    base=(application.json objectives.json "$c/architecture.json" "$c/$s.json" ../../catalogs/azure.json)
    context="$c/context.json"
    groups+=("${base[@]}"); contexts+=("$context")
    python -m resilience_engine validate "${base[@]}" "$context" --format json > "reports/$c-$s.validate.json"
    for fmt in json text; do
      python -m resilience_engine evaluate "${base[@]}" "$context" --format "$fmt" > "reports/$c-$s.$fmt"
    done
  done
  for fmt in json text; do
    python -m resilience_engine compare "${groups[@]}" "${contexts[@]}" --format "$fmt" > "reports/compare-$s.$fmt"
  done
done
python - <<'PY'
import json
from pathlib import Path
for p in sorted(Path("reports").glob("?-*.json")):
    if ".validate." in p.name: continue
    r=json.loads(p.read_text())["result"]
    print("DEMO",p.name,json.dumps({"states":r["capability_states"],"objectives":r["objective_results"],"findings":r["findings"]}))
PY
