#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 2 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 13-model-calculate_UVCs.sh <INPUT_heartFolder> <files_folder> [mesh_path] [--manual]'
    >&2 echo ''
    >&2 echo 'mesh_path  = meshing/myocardium_OUT/myocardium_clean (default)'
    >&2 echo '--manual   pause for manual LA/RA apex/septum selection (alias: --manual-landmarks)'
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/modeling/scripts"

INPUT_heartFolder=$1
input_tags="$2/tags_vent_fibres.json"
etags="$2/etags/"
apex_septum="$2/apex_septum_templates/"
meshing_folder=${3:-meshing/myocardium_OUT/myocardium_clean}
extra_args="${@:4}"

echo "MESHING FOLDER: ${meshing_folder}"

python $SCRIPTS_DIR/main_UVCs.py --heartFolder ${INPUT_heartFolder} \
                                    --input_tags_setup ${input_tags} \
                                    --etags_setup ${etags} \
                                    --apex_septum_setup ${apex_septum} \
                                    --meshing-folder ${meshing_folder} \
                                    ${extra_args}


