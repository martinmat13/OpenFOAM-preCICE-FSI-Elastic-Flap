#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CASE="$ROOT/cases/reference_perpendicular_flap/solid-calculix"

if ! command -v ccx >/dev/null || ! command -v ccx_preCICE >/dev/null; then
  echo "CalculiX ccx/ccx_preCICE is unavailable." >&2
  exit 2
fi

cd "$CASE"
ccx_preCICE -i flap -precice-participant Solid
