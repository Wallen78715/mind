#!/bin/sh
# CM battery with hygiene guard (D1/D5): no bare open().read/write chains allowed
cd "$(dirname "$0")/.."
if grep -rn "open(.*)\.\(read\|write\)" tests/ captain_mind/ scripts/*.py >/dev/null 2>&1; then
  echo "HYGIENE GUARD FAILED: bare open().read/write chain found" >&2
  grep -rn "open(.*)\.\(read\|write\)" tests/ captain_mind/ scripts/*.py >&2
  exit 1
fi
exec python3 -m unittest discover -s tests "$@"
