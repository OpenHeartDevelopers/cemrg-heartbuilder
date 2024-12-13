import os 
import argparse

from cemrg_heartbuilder.segmentation.parameters import Parameters
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(__name__)

TYPES = ['labels', 'thickness', 'vein_cutoff']
def save_parameters_by_type(path2points, base_name, type_name):
    if type_name not in TYPES:
        raise ValueError(f"Invalid type name: {type_name}. Valid types are: {TYPES}")
    
    params = Parameters()
    save_by_type = {
        'labels': params.save_labels,
        'thickness': params.save_thickness,
        'vein_cutoff': params.save_vein_cutoff
    }
    
    filename = f'{base_name}_{type_name}.json'
    params.apply_modifications(getattr(args, 'modify_label', []))

    logger.info(f"Saving {type_name} File: {filename}")
    save_by_type[type_name](os.path.join(path2points, filename))



def main(args):
    path2points = args.path2points
    bname = args.basename 
    
    save_labels = args.save_all or args.save_labels
    save_thickness = args.save_all or args.save_thickness
    save_vein_cutoff = args.save_all or args.save_vein_cutoff

    if save_labels:
        save_parameters_by_type(path2points, bname, 'labels')
    
    if save_thickness:
        save_parameters_by_type(path2points, bname, 'thickness')
    
    if save_vein_cutoff:
        save_parameters_by_type(path2points, bname, 'vein_cutoff')


if __name__ == '__main__' : 
    input_args = argparse.ArgumentParser(description='Create files with default parameters (Optional)')
    input_args.add_argument('path2points', type=str, help='Path to the points file')
    input_args.add_argument('--basename', type=str, help='Base name for the output files ([basename]_labels, [basename]_thickness, [basename]_vein_cutoff)', default='custom')
    input_args.add_argument('--modify-label', type=str, nargs='*', help="Modify label in the format key=value, e.g., --modify-label SVC_label=5 IVC_label=6 RA_BP_label=10")

    save_options_group = input_args.add_argument_group('save Options')
    save_options_group.add_argument('--save-all', action=argparse.BooleanOptionalAction, help='Save all parameters to the console', default=True)
    save_options_group.add_argument('--save-labels', action=argparse.BooleanOptionalAction, help='Save label parameters to the console', default=False)
    save_options_group.add_argument('--save-thickness', action=argparse.BooleanOptionalAction, help='Save thickness parameters to the console', default=False)
    save_options_group.add_argument('--save-vein-cutoff', action=argparse.BooleanOptionalAction, help='Save vein cutoff parameters to the console', default=False)

    args = input_args.parse_args()
    main(args)
   
    
