#!/usr/bin/env bash
set -euo pipefail
p=/workspace/nlb-cloud/v1
w=/workspace/work/wolfman-p2.9VCp07Za
source "$w/checkout/tools/cloud/dependencies.lock"
exec "$PYTHON_HOME/bin/python3" -B "$w/evidence/analysis/audit.py" --repo "$w/checkout" --book "$p/test-data/wolfman" --export "$p/test-data/instead-am_i_a_monster_vn" --pages "$w/evidence/nlb-pages.json" --baseline "$w/evidence/coverage-baseline.json" --out "$1" --archive p1-diagnostic=/workspace/work/page42.pn8LWpsC/publish-baseline/readback.git --archive p1-acceptance=/workspace/work/page42.pn8LWpsC/publish-final/readback.git --archive pr84=/workspace/work/nlb-pr84-final.PoSZdVce/readback.git
