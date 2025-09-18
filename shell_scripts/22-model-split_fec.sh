#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 2 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 22-model-split_fec.sh <INPUT_heartFolder> <files_folder> [mesh_subfolder] '
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/modeling/scripts"

INPUT_heartFolder=$1
files_folder=$2
mesh_subfolder=${3:-myocardium_OUT}
original_mesh="${INPUT_heartFolder}/meshing/${mesh_subfolder}/myocardium_clean"
input_tags="$files_folder/tags_presim.json"
lvrv_tags="$files_folder/tags_lvrv.json"

echo "MESH: $original_mesh"

python $SCRIPTS_DIR/main_fec.py --heartFolder ${INPUT_heartFolder} \
                                    --original_mesh ${original_mesh} \
                                    --input_tags_setup ${input_tags} \
                                    --lvrv_tags ${lvrv_tags}
