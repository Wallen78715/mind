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
# FINAL CLOSURE §017/§018: every run gets its own TMPDIR, reclaimed on exit (the battery leaked ~195 disposable dirs per
# run; repeated validation filled the disk once), and exit status 0 is NOT enough: a runner that dies with status 0
# (os._exit(0) inside a test) prints no summary. Green requires 'Ran N tests' with N > 0 AND the 'OK' line.
MU_BATTERY_LOG="$(mktemp "${TMPDIR:-/tmp}/mu-battery-log-XXXXXX")" || { echo "BATTERY REFUSED: cannot create run log" >&2; exit 3; }
MU_BATTERY_TMP="$(mktemp -d "${TMPDIR:-/tmp}/mu-battery-tmp-XXXXXX")" || { rm -f "$MU_BATTERY_LOG"; echo "BATTERY REFUSED: cannot create run scratch" >&2; exit 3; }
trap 'rm -rf "$MU_BATTERY_TMP" "$MU_BATTERY_LOG"' EXIT
trap 'exit 130' INT TERM
TMPDIR="$MU_BATTERY_TMP" TMP="$MU_BATTERY_TMP" TEMP="$MU_BATTERY_TMP" python3 -m unittest discover -s tests "$@" 2>"$MU_BATTERY_LOG"
rc=$?
cat "$MU_BATTERY_LOG" >&2
if [ "$rc" -eq 0 ]; then
  if ! grep -Eq '^Ran [1-9][0-9]* tests? in ' "$MU_BATTERY_LOG" || ! grep -Eq '^OK( \(|$)' "$MU_BATTERY_LOG"; then
    echo "BATTERY INVALID: exit status 0 without the completion markers ('Ran N tests' with N > 0 and 'OK'): the runner did not finish (exit zero is not a complete run)" >&2
    exit 6
  fi
fi
exit "$rc"
