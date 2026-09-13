#!/bin/sh
# CM battery with hygiene guard (D1/D5): no bare open().read/write chains allowed
cd "$(dirname "$0")/.."
if grep -rn "open(.*)\.\(read\|write\)" tests/ captain_mind/ mind_universe/ scripts/*.py >/dev/null 2>&1; then
  echo "HYGIENE GUARD FAILED: bare open().read/write chain found" >&2
  grep -rn "open(.*)\.\(read\|write\)" tests/ captain_mind/ mind_universe/ scripts/*.py >&2
  exit 1
fi
# MU-M0 target identity (constitution §11.2): the shell states the candidate it
# believes it is testing; python must resolve the same tree or the battery is
# REFUSED. Wrong-tree green is invalid.
if [ -z "$MU_EXPECTED_HEAD" ] && git rev-parse HEAD >/dev/null 2>&1; then
  MU_EXPECTED_HEAD="$(git rev-parse HEAD)"; export MU_EXPECTED_HEAD
  MU_EXPECTED_ROOT="$(git rev-parse --show-toplevel)"; export MU_EXPECTED_ROOT
fi
python3 -m mind_universe.target_identity || { echo "BATTERY REFUSED: target identity not proven" >&2; exit 2; }
exec python3 -m unittest discover -s tests "$@"
