#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 2 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 08-meshg-cgal_meshing.sh CASE_DIR [SEGNAME] [OUTMSH_SDIR] [M3D_DIR]'
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/meshing/scripts"

CASE_DIR=$1
# SEG_DIR=$CASE_DIR/segmentations
SEG_DIR=$CASE_DIR/meshing
MSH_DIR=$CASE_DIR/meshing


PARFILE=heart_data.par
SEGNAME="${2:-seg_final_smooth.inr}"
OUTMSH_SDIR="${3:-myocardium_OUT}"
OUTMSH=$MSH_DIR/$OUTMSH_SDIR

if [ $# -ge 4 ]; then
    M3D_PATH=$4/meshtools3d
else
    M3D_PATH="meshtools3d"
fi

echo "SEG_DIR: $SEG_DIR"
echo "SCRIPTS_DIR: $SCRIPTS_DIR"
echo "MSH_DIR: $MSH_DIR"
echo "SEGNAME: $SEGNAME"

python $SCRIPTS_DIR/get_meshing_parfile.py --base-dir $MSH_DIR  --filename $PARFILE \
                                            --seg_dir $SEG_DIR \
                                            --seg_name $SEGNAME \
                                            --name heart_mesh \
                                            --outdir $OUTMSH \
                                            --print 

echo "===== CGAL MESHING (meshtools3d) ======"
echo "meshtools3d path: $M3D_PATH"
export TBB_NUM_THREADS=$(nproc)
$M3D_PATH/meshtools3d -f $MSH_DIR/$PARFILE 

