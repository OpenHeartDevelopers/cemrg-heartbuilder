#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 06-segmt-clean_segmentation.sh CASE_DIR [move]'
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

POINTS=$BDIR/points.json
GEOMETRY=$CASE_DIR/geometry.json

LABELS=$BDIR/custom_labels.json
THICKNESS=$BDIR/custom_thickness.json
VEINCUT=$BDIR/custom_vein_cutoff.json

echo "===== CLEAN SEGMENTATION ======"
python $SCRIPTS_DIR/6_clean_seg.py $BDIR --points-json $POINTS --origin-spacing-json $GEOMETRY --labels-file $LABELS --thickness-file $THICKNESS  

# checkl if there is a second argument called 'move'
if [ $# -eq 2 ] && [ $2 == "move" ]; then
    echo "===== MOVE SEGMENTATION ======"
    mv $BDIR/seg_s5.nrrd $CASE_DIR/meshing/seg_final.nrrd
fi