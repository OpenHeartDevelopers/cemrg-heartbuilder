import os
import sys

import argparse
import warnings

from cemrg_heartbuilder.common.json_utils import load_json, save_json
from cemrg_heartbuilder.modeling.mesh_utils import *
from cemrg_heartbuilder.modeling.meshtools_utils import *

from cemrg_heartbuilder.common.ioutils import BasicCommands
from cemrg_heartbuilder.common.MeshtoolWrapper import MeshtoolWrapper
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def main(args):
    
	warnings.warn("MAKE SURE INPUT TAGS ARE CORRECT")

	heartFolder = args.heartFolder
	input_tags = args.input_tags_setup
	lvrv_tags = args.lvrv_tags
	original_mesh = args.original_mesh
      
	print(f' ARGS: {args}')

	# ----------------------------------------------------------------------------------------------
	# Splitting the FEC
	# ----------------------------------------------------------------------------------------------
	logger.info(" ## Splitting the FEC (fast endocardial conduction) zone ## ")
	logger.info(" ## This allows material/fibre properties to be assigned to the LV and RV independently ## ")
      
	original_tags = load_json(input_tags)
	new_tags = load_json(lvrv_tags)
      
	myo_av_fec_bb = os.path.join(heartFolder,"/pre_simulation/myocardium_AV_FEC_BB")
	myo_av_fec_bb_output = os.path.join(heartFolder,"/sims_folder/myocardium_AV_FEC_BB_lvrv")
	separate_FEC_lvrv(f"{original_mesh}.elem",
                           f"{myo_av_fec_bb}.elem",
                           os.path.join(heartFolder, "/sims_folder/LV_endo.surf"),
                           os.path.join(heartFolder, "/sims_folder/RV_endo.surf"),
                           f"{myo_av_fec_bb}_lvrv.elem",
                           original_tags,
                           new_tags)                                                                       
      
	bcmd = BasicCommands()
	bcmd.mycp(f'{myo_av_fec_bb}.lon', f'{myo_av_fec_bb}_lvrv.lon')
	bcmd.mycp(f'{myo_av_fec_bb}.pts', f'{myo_av_fec_bb}_lvrv.pts')
	
	mshtl = MeshtoolWrapper()
	mshtl.set_log_dir(os.path.join(heartFolder, 'sims_folder', 'logs'))
	mshtl.convert(f'{myo_av_fec_bb}_lvrv', myo_av_fec_bb_output, '', 'carp_txt')
	mshtl.convert(f'{myo_av_fec_bb}_lvrv', myo_av_fec_bb_output, '', 'vtk')
    

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.formatter_class = argparse.ArgumentDefaultsHelpFormatter

    parser.add_argument('--heartFolder', type=str, default=None,
                        help='Provide path to the heart folder')

    parser.add_argument('--original_mesh', type=str, default=None,
                        help='Provide path to original mesh (before tag reassignment')

    parser.add_argument('--input_tags_setup', type=str, default="./parfiles/input_tags_setup.json",
                        help='Provide json file with input tags settings')

    parser.add_argument('--lvrv_tags', type=str, default=None,
                        help='Provide json file with input tags settings for split FEC')


    args = parser.parse_args()

    main(args)