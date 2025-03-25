#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 01-segmt-create_cylinders.sh CASE_DIR '
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/")

eval $ROOT_DIR/shell_scripts/01-segmt-create_cylinders.sh $1

eval $ROOT_DIR/shell_scripts/02-segmt-create_svc_ivc.sh $1 

eval $ROOT_DIR/shell_scripts/03-segmt-cut_vessels.sh $1 

eval $ROOT_DIR/shell_scripts/04-segmt-create_myocardium.sh $1 

eval $ROOT_DIR/shell_scripts/05-segmt-create_valve_planes.sh $1 

eval $ROOT_DIR/shell_scripts/06-segmt-clean_segmentation.sh $1