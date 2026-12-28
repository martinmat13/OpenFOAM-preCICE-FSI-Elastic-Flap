#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CASE="$ROOT/cases/reference_perpendicular_flap/fluid-openfoam"

if ! command -v blockMesh >/dev/null || ! command -v pimpleFoam >/dev/null; then
  echo "OpenFOAM blockMesh/pimpleFoam is unavailable." >&2
  exit 2
fi

cd "$CASE"
blockMesh
checkMesh
./run.sh
