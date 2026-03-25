#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 10-meshg-mesh_verification.sh CASE_DIR [MYO_OUT] [MSHNAME]'
    >&2 echo 'Arguments:'
    >&2 echo '  CASE_DIR: The directory where the meshing folder is located'
    >&2 echo '  MYO_OUT: The name of the output directory for the myocardium mesh (default: myocardium_OUT)'
    >&2 echo '  MSHNAME: The name of the mesh file (default: myocardium_clean)'
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/meshing/scripts"

CASE_DIR=$1
MYO_OUT="${2:-myocardium_OUT}"
MSHNAME="${3:-myocardium_clean}"

BDIR=$CASE_DIR/meshing/$MYO_OUT

python $SCRIPTS_DIR/mesh_preliminary_test.py -dir $BDIR -msh $MSHNAME 