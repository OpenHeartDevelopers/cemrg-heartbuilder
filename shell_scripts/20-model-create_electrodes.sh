#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 20-model-create_electrodes.sh <INPUT_heartFolder> [--manual]'
    >&2 echo ''
    >&2 echo '--manual  pause for manual SAN seed point selection (alias: --manual-san)'
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/modeling/scripts"

INPUT_heartFolder=$1
fascicles_settings=$INPUT_heartFolder/fascicles_settings.json
extra_args="${@:2}"

cp ${INPUT_heartFolder}/parfiles/fascicles_settings.json ${fascicles_settings}

python $SCRIPTS_DIR/main_electrodes.py --heartFolder ${INPUT_heartFolder} \
                                       --fascicles_settings ${fascicles_settings} \
                                       ${extra_args}
                        
