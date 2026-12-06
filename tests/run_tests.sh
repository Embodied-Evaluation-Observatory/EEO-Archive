#!/usr/bin/env bash
# Unit tests (errata semantics) then the byte-for-byte fixture gate.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m unittest tests.test_icc_estimand -v
bash tests/run_fixture.sh
