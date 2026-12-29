#!/usr/bin/env bash
set -euo pipefail

# Project entry script:
# 1. Validate the OpenFOAM executables.
# 2. Enter the fluid participant directory.
# 3. Generate and validate the mesh.
# 4. Start the preCICE fluid adapter run.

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
