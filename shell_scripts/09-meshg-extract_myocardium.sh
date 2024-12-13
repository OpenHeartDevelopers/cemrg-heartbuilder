#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 2 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 09-meshg-extract_myocardium.sh CASE_DIR [MYO_OUT] [MSHNAME] [MESHTOOLS_DIR] [LABELS_JSON_FILE]'
    >&2 echo ''
    >&2 echo 'Arguments:'
    >&2 echo '  CASE_DIR: The directory where the meshing folder is located'
    >&2 echo '  MYO_OUT: The name of the output directory for the myocardium mesh (default: myocardium_OUT)'
    >&2 echo '  MSHNAME: The name of the mesh file (default: heart_mesh)'
    >&2 echo '  MESHTOOLS_DIR: The directory where the meshtools3d executable is located (default: $HOME/installs/carp/meshtool/standalones)'
    >&2 echo '  LABELS_JSON_FILE: The path to a JSON file containing the labels to be used for the mesh postprocessing'
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/meshing/scripts"

CASE_DIR=$1
MYO_OUT="${2:-myocardium_OUT}"
MSHNAME="${3:-heart_mesh}"

BDIR=$CASE_DIR/meshing/$MYO_OUT

if [ $# -eq 4 ]; then
    MESHTOOLS_DIR=$4
else
    MESHTOOLS_DIR="$HOME/installs/carp/meshtool/standalones"
fi

if [ $# -eq 5 ]; then
    echo "Using custom parameters"
    LABELS_JSON_FILE=$5
    python $SCRIPTS_DIR/mesh_postprocessing.py -dir $BDIR -msh $MSHNAME --replace-labels $LABELS_JSON_FILE --meshtool-path $MESHTOOLS_DIR --simplify-topology 
    python $SCRIPTS_DIR/relabel_mesh.py -dir $BDIR -msh myocardium --replace-labels $LABELS_JSON_FILE 
    python $SCRIPTS_DIR/relabel_mesh.py -dir $BDIR -msh myocardium_smooth --replace-labels $LABELS_JSON_FILE 

else
    python $SCRIPTS_DIR/mesh_postprocessing.py -dir $BDIR -msh $MSHNAME --meshtool-path $MESHTOOLS_DIR --simplify-topology 
    python $SCRIPTS_DIR/relabel_mesh.py -dir $BDIR -msh myocardium
    python $SCRIPTS_DIR/relabel_mesh.py -dir $BDIR -msh myocardium_smooth
fi