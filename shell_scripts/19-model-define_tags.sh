#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 2 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 19-model-define_tags.sh <INPUT_heartFolder> <parfiles>'
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/modeling/scripts"

INPUT_heartFolder=$1
files_folder=$2
mesh="${INPUT_heartFolder}/atrial_fibres/myocardium_fibres_l"
BiV_folder="${INPUT_heartFolder}/surfaces_uvc/BiV"
input_tags="${files_folder}/tags_presim.json"
BB_settings="${files_folder}/bachmann_bundle_fec_settings.json"

LA_folder="${INPUT_heartFolder}/surfaces_uvc_LA/la/"
RA_folder="${INPUT_heartFolder}/surfaces_uvc_RA/ra/"

python $SCRIPTS_DIR/main_tags.py --heartFolder ${INPUT_heartFolder} \
                                    --meshPath ${mesh} \
                                    --bivFolder ${BiV_folder} \
                                    --laFolder ${LA_folder} \
                                    --raFolder ${RA_folder} \
                                    --input_tags_setup ${input_tags} \
                                    --input_BB_settings ${BB_settings}
