#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 03-segmt-cut_vessels.sh CASE_DIR'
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

echo "===== CUT VESSELS ======"
python $SCRIPTS_DIR/3_cut_vessels.py $BDIR --seg-name seg_s2a.nrrd --origin-spacing-json $GEOMETRY --labels-file $LABELS --thickness-file $THICKNESS --vein-cutoff-file $VEINCUT 