set -euo pipefail

if [ $# -lt 1 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: setup_mri_to_canon CASE_DIR [SEGNAME]'
    >&2 echo 'Assumes CASE_DIR/segmentations exists'
    exit 1
fi


# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/segmentation/scripts"

CASE_DIR=$1
SEGNAME=${2:-seg_corrected.nrrd}
SEG_DIR=$CASE_DIR/segmentations
REFERENCE_DIR="$CASE_DIR/reference"

echo "Moving $SEG_DIR to $REFERENCE_DIR"
mv "$SEG_DIR" "$REFERENCE_DIR"

echo "Creating new $SEG_DIR"
mkdir -p "$SEG_DIR"

echo "Transforming MRI to canonical transformation files to $SEG_DIR"
cmd="python $SCRIPTS_DIR/mri_convert_space_to.py canonical -in $REFERENCE_DIR/$SEGNAME --output-folder $SEG_DIR"

echo 
echo "RUNNING COMMAND: $cmd"
echo

eval $cmd

echo "Copying points.json to $SEG_DIR if it exists"
if [ -f "$REFERENCE_DIR/points.json" ]; then
    cp "$REFERENCE_DIR/points.json" "$SEG_DIR/"
else
    echo "No points.json found in $REFERENCE_DIR"
fi

