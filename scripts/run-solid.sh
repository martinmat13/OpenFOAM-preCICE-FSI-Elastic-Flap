#!/usr/bin/env bash
set -euo pipefail

# Project entry script:
# Validate the CalculiX executables, enter the solid participant directory,
# and connect CalculiX to preCICE using the Solid participant configuration.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CASE="$ROOT/cases/reference_perpendicular_flap/solid-calculix"

if ! command -v ccx >/dev/null || ! command -v ccx_preCICE >/dev/null; then
  echo "CalculiX ccx/ccx_preCICE is unavailable." >&2
  exit 2
fi

cd "$CASE"
ccx_preCICE -i flap -precice-participant Solid
