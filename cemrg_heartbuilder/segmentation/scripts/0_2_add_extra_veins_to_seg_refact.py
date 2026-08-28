import os
import argparse

from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

#import seg_scripts.Labels as L
from cemrg_heartbuilder.segmentation.process_handler import add_extra_veins_to_seg

def main(args) :
    
    add_extra_veins_to_seg(args)
    
if __name__ == "__main__" : 
    parser = argparse.ArgumentParser(description='To run: python3 create_extra_veins.py [path2points]')
    parser.add_argument("path_to_points")
    parser.add_argument("--which-vein", "-which-vein", choices=['LSPV', 'LIPV', 'RSPV', 'RIPV', 'LAA'], default='LIPV', help="Which vein to create")
    parser.add_argument("--origin-spacing-json", "-origin-spacing", type=str, required=False, default="", help="Name of the json file containing the origin and spacing")
    
    optional_group = parser.add_argument_group('Optional arguments')
    optional_group.add_argument("--modify-label", "-modify-label", nargs='*', help="Modify label in the format key=value, e.g., --modify-label SVC_label=5 IVC_label=6 RA_BP_label=10")
    optional_group.add_argument("--seg-name", "-seg-name", type=str, default="seg_corrected.nrrd")
    optional_group.add_argument("--is-mri", "-mri", action=argparse.BooleanOptionalAction, default=True, help="If the image is an MRI image")

    args = parser.parse_args()
    main(args)