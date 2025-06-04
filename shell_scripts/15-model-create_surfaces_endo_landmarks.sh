#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 2 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 15-model-create_surfaces_endo_landmarks.sh <INPUT_heartFolder> <parfiles> [MNAME]'
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/modeling/scripts"

INPUT_heartFolder=$1

parfiles=$2
heart_name=${INPUT_heartFolder}
echo ${heart_name}

mkdir -p ${heart_name}/atrial_fibres

MNAME="${3:-myocardium_clean_bayer_60_-60}"
MESHNAME="${heart_name}/surfaces_uvc/$MNAME"
UACFOLDER="${heart_name}/atrial_fibres/UAC/"

python $SCRIPTS_DIR/main_mesh.py --meshname ${MESHNAME} \
                        --outdir ${UACFOLDER} \
                        --raa_apex_file ${heart_name}/raa_apex.txt \
                        --input_tags_setup ${parfiles}/tags_atrial_fibres.json \
                        --surface endo \
                        --heartFolder ${INPUT_heartFolder}

echo "Copying raa_apex.txt to ${UACFOLDER}/ra/raa_apex.txt"
cp ${heart_name}/raa_apex.txt ${UACFOLDER}/ra/raa_apex.txt
