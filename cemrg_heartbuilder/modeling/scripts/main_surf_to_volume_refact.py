import os
import sys
import argparse
import warnings

from cemrg_heartbuilder.modeling.carp_wrapper import CarpWrapper
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def main(args):

	heart_folder = args.heartFolder
	atrium = args.atrium
    
	carp_runner = CarpWrapper(heart_folder=heart_folder)
	carp_runner.set_log_dir(os.path.join(heart_folder, 'logs'))
	carp_runner.main_surf_to_volume_process(atrium)

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.formatter_class = argparse.ArgumentDefaultsHelpFormatter

    parser.add_argument('--heartFolder', type=str, default='', help='If set, will use default input names')
    
    parser.add_argument('--atrium', '-atrium', type=str, choices=['la', 'ra'], help='Choose atrium to process')

    args = parser.parse_args()

    main(args)