#!/usr/bin/env bash
set -e -u

# Fluid participant runner. It creates a log, regenerates the mesh, starts
# pimpleFoam through the shared OpenFOAM helper, and records finish details.
. ../tools/log.sh
exec > >(tee --append "$LOGFILE") 2>&1

blockMesh

../tools/run-openfoam.sh "$@"

close_log
