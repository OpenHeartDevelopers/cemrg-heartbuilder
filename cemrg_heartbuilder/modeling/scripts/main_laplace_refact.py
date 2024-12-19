import os
import sys

from cemrg_heartbuilder.modeling.file_utils import *
from cemrg_heartbuilder.modeling.carp_wrapper import CarpWrapper
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

import argparse
import warnings

def main(args):

	warnings.warn("The following executables should be in your PATH: carp.pt, igbextract, GlVTKConvert.")
    
	carp_runner = CarpWrapper(heart_folder=args.heartFolder)
	carp_runner.set_log_dir(os.path.join(args.heartFolder, 'logs'))
    
	carp_runner.main_laplace_process(args.atrium, args.parfile)


if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.formatter_class = argparse.ArgumentDefaultsHelpFormatter

    parser.add_argument('--heartFolder', type=str, default='', help='If set, will use default input names')
    
    parser.add_argument('--atrium', '-atrium', type=str, choices=['la', 'ra'], help='Choose atrium to process')

    parser.add_argument('--parfile', type=str, default="./parfiles/carpf_laplace_endo_epi.par",
                        help='Provide the par file for the Laplace solution')    

    args = parser.parse_args()

    main(args)