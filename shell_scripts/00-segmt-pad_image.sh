#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 00-segmt-pad_image CASE_DIR [PAD_SIZE] [ORIGIN_SPACING] [SEGNAME] [POINTS]'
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

PAD_SIZE=${2:-20}
ORIGIN_SPACING=${3:-geometry.json}
SEGNAME=${4:-seg_corrected.nrrd}

echo $BDIR 
echo $PAD_SIZE
echo $CASE_DIR/$ORIGIN_SPACING

if [ $# -eq 5 ]; then 
    echo $BDIR/$5
    python $SCRIPTS_DIR/0_pad_image.py $BDIR --origin-spacing-json $CASE_DIR/$ORIGIN_SPACING --seg-name $SEGNAME --pad-size $PAD_SIZE --points-json $BDIR/$5
else
    python $SCRIPTS_DIR/0_pad_image.py $BDIR --origin-spacing-json $CASE_DIR/$ORIGIN_SPACING --seg-name $SEGNAME --pad-size $PAD_SIZE 
fi

