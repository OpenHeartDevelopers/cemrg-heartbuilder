#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: $SH_NAME CASE_DIR [-f FUNCTION_NUMS...]'
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")

CASE_DIR=$1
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



echo "===== CREATE CYLINDERS ======"
python $SCRIPTS_DIR/1_create_cylinders.py $BDIR --points-json $POINTS --origin-spacing-json $GEOMETRY -svc -ivc --seg-name $SEGNAME
