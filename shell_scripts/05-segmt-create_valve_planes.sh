#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 05-segmt-create_valve_planes.sh CASE_DIR [-f FUNCTION_NUMS...]'
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")

CASE_DIR=$1
shift
BDIR=$CASE_DIR/segmentations
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/segmentation/scripts"

echo "ROOT_DIR: $ROOT_DIR"
echo "SCRIPTS_DIR: $SCRIPTS_DIR"
echo "BDIR: $BDIR"

SEGNAME="seg_corrected.nrrd"
POINTS=$BDIR/points.json
GEOMETRY=$CASE_DIR/geometry.json

LABELS=$BDIR/custom_labels.json
THICKNESS=$BDIR/custom_thickness.json
VEINCUT=$BDIR/custom_vein_cutoff.json

echo "===== CREATE VALVES ======"
python $SCRIPTS_DIR/5_create_valve_planes.py $BDIR --origin-spacing-json $GEOMETRY --points-json $POINTS --labels-file $LABELS --thickness-file $THICKNESS "$@"