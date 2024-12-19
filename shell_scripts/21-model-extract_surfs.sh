#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 2 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 21-model-extract_surfs.sh <INPUT_heartFolder> <files_folder> '
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/modeling/scripts"

INPUT_heartFolder=$1
files_folder=$2

mesh="${INPUT_heartFolder}/atrial_fibres/myocardium_AV_FEC_BB"
BiV_folder="${INPUT_heartFolder}/surfaces_uvc/BiV"
input_tags="$files_folder/tags_presim.json"
atria_map_settings="$files_folder/atria_map_settings.json"
electrodes_names="fascicles_lv.vtx,fascicles_rv.vtx,SAN.vtx"

LA_folder="${INPUT_heartFolder}/surfaces_uvc_LA/la/"
RA_folder="${INPUT_heartFolder}/surfaces_uvc_RA/ra/"

python $SCRIPTS_DIR/main_surfs_presim.py --heartFolder ${INPUT_heartFolder} \
                                --meshPath ${mesh} \
                                --bivFolder ${BiV_folder} \
                                --laFolder ${LA_folder} \
                                --raFolder ${RA_folder} \
                                --input_tags_setup ${input_tags} \
                                --map_settings ${atria_map_settings} \
                                --electrodes_names ${electrodes_names}
							 