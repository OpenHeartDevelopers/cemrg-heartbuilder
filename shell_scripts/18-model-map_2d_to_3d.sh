#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 2 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: 15-model-create_surfaces_endo_landmarks.sh <INPUT_heartFolder> <parfiles>'
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/modeling/scripts"

INPUT_heartFolder=$1
parfiles=$2

FCH="${INPUT_heartFolder}/surfaces_uvc/myocardium_clean_bayer_60_-60"
UACFOLDER="${INPUT_heartFolder}/atrial_fibres/UAC/"

# ---------------------------------------------------------------------------------

python3 $SCRIPTS_DIR/main_laplace.py --meshname ${UACFOLDER}/la/la \
                                        --endo ${UACFOLDER}/la/la_endo.surf \
                                        --epi ${UACFOLDER}/la/la_epi.surf \
                                        --outdir ${UACFOLDER}/la/endo_epi/ \
                                        --parfile ${parfiles}/carpf_laplace_endo_epi.par

python3 $SCRIPTS_DIR/main_laplace.py --meshname ${UACFOLDER}/ra/ra \
                                        --endo ${UACFOLDER}/ra/ra_endo.surf \
                                        --epi ${UACFOLDER}/ra/ra_epi.surf \
                                        --outdir ${UACFOLDER}/ra/endo_epi/ \
                                        --parfile ${parfiles}/carpf_laplace_endo_epi.par

# ---------------------------------------------------------------------------------

python3 $SCRIPTS_DIR/main_surf_to_volume.py --meshname ${UACFOLDER}/la/la \
                                                --meshname_uac ${UACFOLDER}/LA_endo/Fibre_endo_l \
                                                --endo_fibres ${UACFOLDER}/LA_endo/Fibre_endo_l.lon \
                                                --epi_fibres ${UACFOLDER}/LA_endo/Fibre_epi_l.lon \
                                                --endo_epi_laplace ${UACFOLDER}/la/endo_epi/phie.dat \
                                                --outmeshname ${UACFOLDER}/la/la_fibres_l

# ---------------------------------------------------------------------------------

python3 $SCRIPTS_DIR/main_surf_to_volume.py --meshname ${UACFOLDER}/ra/ra \
                                                --meshname_uac ${UACFOLDER}/RA_endo/Fibre_endo_l \
                                                --endo_fibres ${UACFOLDER}/RA_endo/Fibre_endo_l.lon \
                                                --epi_fibres ${UACFOLDER}/RA_endo/Fibre_epi_l.lon \
                                                --endo_epi_laplace ${UACFOLDER}/ra/endo_epi/phie.dat \
                                                --outmeshname ${UACFOLDER}/ra/ra_fibres_l

# ---------------------------------------------------------------------------------

echo "Mapping to biatrial mesh..."

CMD="cp ${UACFOLDER}/la/la.nod ${UACFOLDER}/la/la_fibres_l_sheet.nod;cp ${UACFOLDER}/la/la.eidx ${UACFOLDER}/la/la_fibres_l_sheet.eidx"
eval $CMD

CMD="cp ${UACFOLDER}/ra/ra.nod ${UACFOLDER}/ra/ra_fibres_l_sheet.nod;cp ${UACFOLDER}/ra/ra.eidx ${UACFOLDER}/ra/ra_fibres_l_sheet.eidx"
eval $CMD

CMD="meshtool insert submesh -submsh=${UACFOLDER}/la/la_fibres_l_sheet -msh=${UACFOLDER}/biatrial/biatrial -ofmt=carp_txt -outmsh=${UACFOLDER}/biatrial/biatrial_la_fibres"
eval $CMD

CMD="meshtool convert -imsh=${UACFOLDER}/biatrial/biatrial_la_fibres -omsh=${UACFOLDER}/biatrial/biatrial_la_fibres.vtk"
eval $CMD

CMD="meshtool insert submesh -submsh=${UACFOLDER}/ra/ra_fibres_l_sheet -msh=${UACFOLDER}/biatrial/biatrial_la_fibres -ofmt=carp_txt -outmsh=${UACFOLDER}/biatrial/biatrial_fibres_l"
eval $CMD

CMD="meshtool convert -imsh=${UACFOLDER}/biatrial/biatrial_fibres_l -omsh=${UACFOLDER}/biatrial/biatrial_fibres_l.vtk"
eval $CMD

rm ${UACFOLDER}/biatrial/biatrial_la_fibres*

echo "Mapping to four-chamber mesh..."

CMD="cp ${UACFOLDER}/biatrial/biatrial.nod ${UACFOLDER}/biatrial/biatrial_fibres_l.nod;cp ${UACFOLDER}/biatrial/biatrial.eidx ${UACFOLDER}/biatrial/biatrial_fibres_l.eidx"
eval $CMD

CMD="meshtool insert submesh -submsh=${UACFOLDER}/biatrial/biatrial_fibres_l -msh=${FCH} -ofmt=carp_txt -outmsh=${INPUT_heartFolder}/atrial_fibres/myocardium_fibres_l"
eval $CMD

CMD="meshtool convert -imsh=${INPUT_heartFolder}/atrial_fibres/myocardium_fibres_l -omsh=${INPUT_heartFolder}/atrial_fibres/myocardium_fibres_l.vtk"
eval $CMD