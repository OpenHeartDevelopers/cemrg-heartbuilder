import os
import sys
import argparse
import warnings

from cemrg_heartbuilder.modeling.FourChamberModeler import FourChamberModeler
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def main(args):

	warnings.warn("MAKE SURE YOU HAVE SELECTED APEX/SEPTUM IN THE LA/RA")
	warnings.warn("MAKE SURE TAGS IN ETAGS FILES ARE CORRECT")

	etagsFolder = args.etags_setup

	heartFolder = args.heartFolder
	mesh=os.path.join(heartFolder, args.meshing_folder) # meshing/myocardium_OUT/myocardium
    
	fch_runner = FourChamberModeler(heart_folder=heartFolder, fully_automatic=not args.manual_landmarks)
	fch_runner.set_log_dir(os.path.join(heartFolder, 'logs'))
	fch_runner.set_sdir_type('mesh', args.meshing_folder)
    
    # main_uvc_process(self, input_tags: str, etags:str, apex_septum:str, msh_subpath=SDIR['mesh'])
	fch_runner.main_uvc_process(args.input_tags_setup, etagsFolder, args.apex_septum_setup, args.meshing_folder)


if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.formatter_class = argparse.ArgumentDefaultsHelpFormatter
	
    parser.add_argument('--heartFolder', type=str, default=None, help='Provide path to the heart folder')
	
    parser.add_argument('--input_tags_setup', type=str, default="./parfiles/input_tags_setup.json", help='Provide json file with input tags settings')
	
    parser.add_argument('--etags_setup', type=str, default="./parfiles/etags", help='Provide folder with etags files for BiV, LA and RA')
	
    parser.add_argument('--apex_septum_setup', type=str, default="./parfiles/apex_septum_templates", help='Provide folder with templates for LA/RA apex and septum vtx files')
	
    parser.add_argument('--meshing-folder', type=str, default='meshing/myocardium_OUT/myocardium')

    parser.add_argument('--manual-landmarks', '--manual', action='store_true',
                        help='If set, pause and prompt the user to select LA/RA apex and septum landmarks manually')

    args = parser.parse_args()

    main(args)
