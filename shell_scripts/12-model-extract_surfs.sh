#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 2 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 12-model-extract_surfs.sh <INPUT_heartFolder> <files_folder> [meshing_path]'
    >&2 echo ''
    >&2 echo 'meshing_path = meshing/myocardium_OUT/myocardium_clean (default)'
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/modeling/scripts"

INPUT_heartFolder=$1
input_tags="$2/tags_vent_fibres.json"
apex_septum="$2/apex_septum_templates/"
meshname="${3:-meshing/myocardium_OUT/myocardium_clean}" 

echo "MESHNAME: ${meshname}"

python $SCRIPTS_DIR/main_surfs.py --heartFolder ${INPUT_heartFolder} \
                                    --input_tags_setup ${input_tags} \
                                    --apex_septum_setup ${apex_septum} \
                                    -msh ${meshname}

echo 
echo "Use CemrgApp to select the points for model creation!"
echo

