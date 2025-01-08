#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 2 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 11-meshg-setup_model_parameters.sh CASE_DIR '
    >&2 echo 'Arguments:'
    >&2 echo '  CASE_DIR: The directory where the meshing folder is located'
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/meshing/scripts"

CASE_DIR=$1

python $SCRIPTS_DIR/get_model_creation_params.py -dir $CASE_DIR

echo 
echo "Use CemrgApp to select the points for model creation!"
echo

