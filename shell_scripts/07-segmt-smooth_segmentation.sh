set -euo pipefail

if [ $# -lt 2 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 07-segmt-smooth_segmentation.sh CASE_DIR SEGTOOLS_DIR SEGNAME (no ext)'
    exit 1
fi

# attention message to set the correct environment to SEGTOOLS_DIR
echo 
echo "Please make sure that the correct environment is set for the SEGTOOLS folder"
echo 


# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/segmentation/scripts"

CASE_DIR=$1
# BDIR=$CASE_DIR/segmentations
BDIR=$CASE_DIR/meshing
SEGTOOLS_DIR="$2"
SEGNAME="$3"

echo "ROOT_DIR: $ROOT_DIR"
echo "SCRIPTS_DIR: $SCRIPTS_DIR"
echo "BDIR: $BDIR"

export PYTHONPATH=$PYTHONPATH:$ROOT_DIR 
python $SCRIPTS_DIR/7_smooth_segmentation.py -dir $BDIR \
                                            --input "$SEGNAME".nrrd \
                                            --output "$SEGNAME"_smooth.nrrd \
                                            --segtools-dir $SEGTOOLS_DIR \
                                            --convert-to-inr \
                                            --debug # shows output of segtools


echo 
echo "Please make sure that the correct environment is set for the SEGTOOLS folder"
echo 