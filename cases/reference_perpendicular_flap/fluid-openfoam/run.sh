#!/usr/bin/env bash
set -e -u

. ../tools/log.sh
exec > >(tee --append "$LOGFILE") 2>&1

blockMesh

../tools/run-openfoam.sh "$@"

close_log
