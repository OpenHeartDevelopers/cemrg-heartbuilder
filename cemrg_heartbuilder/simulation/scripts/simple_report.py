import os
import argparse
import numpy as np

from cemrg_heartbuilder.common.json_utils import load_json
from cemrg_heartbuilder.modeling.file_utils import read_elem
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

TAGS = {
    'ventricles' : ['LV', 'RV', 'FEC', 'FEC_RV', 'FEC_SV'],
    'atria' : ['LA', 'RA', 'BB']
}

def get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Create submission files for simulation')
   
    parser.add_argument('heartFolder', type=str, help='Path to the heart folder')
    parser.add_argument('--parfiles-folder', '-parfiles-folder', type=str, help='Path to the parfiles folder', default='parfiles')
    parser.add_argument('--sims-folder', '-sims-folder', type=str, help='Path to the simulations folder', default='sims_folder')
    parser.add_argument('--output-folder', '-output-folder', type=str, help='Path to the output folder', default='simulation_outputs')
    parser.add_argument('--simulation-mesh', '-simulation-mesh', type=str, help='Path to the simulation mesh', default='myocardium_AV_FEC_BB_lvrv')
    parser.add_argument('--append-output-to', '-append-output-to', type=str, help='Append output to file', default=None)

    return parser


def find_file_in_folder(folder, filename) : 
    for root, dirs, files in os.walk(folder):
        if filename in files:
            return os.path.join(root, filename)
    return None

def main(args): 
    heart_folder = args.heartFolder
    parfiles = os.path.join(heart_folder, args.parfiles_folder)
    output_folder = os.path.join(heart_folder, args.output_folder)

    tags_file = find_file_in_folder(parfiles, 'tags_lvrv.json')
    if not tags_file:
        logger.error('Could not find tags file')
        return
    
    tags = load_json(tags_file)
    try: 
        print(tags['FEC'])
    except KeyError:
        tags['FEC'] = tags['FEC_LV']

    activation_file = find_file_in_folder(output_folder, 'Y.txt')
    if not activation_file:
        logger.error('Could not find activation file')
        return
    
    activation_data = np.loadtxt(activation_file, dtype=float) # A_TAT, V_TAT

    mesh_path = os.path.join(heart_folder, args.sims_folder, f'{args.simulation_mesh}.elem')
    if not os.path.exists(mesh_path):
        logger.error(f'Could not find mesh file {mesh_path}')
        return
    
    elem = read_elem(mesh_path)
    elem_tags = elem[:, -1]

    n_elem_dict = {'ventricles' : 0, 'atria' : 0}
    for key, value in TAGS.items():
        for tag in value:
            n_elem_dict[key] += np.sum(elem == tags[tag])

    case_name = os.path.basename(heart_folder)
    report_string = f'{case_name},{n_elem_dict["ventricles"]},{activation_data[1]},{n_elem_dict["atria"]},{activation_data[0]}'
    
    if args.append_output_to:
        write_type = 'w' if not os.path.exists(args.append_output_to) else 'a'
        with open(args.append_output_to, write_type) as f:
            if write_type == 'w' : 
                f.write('Case,Ventricles,V_TAT,Atria,A_TAT\n')
            f.write(report_string + '\n')
    
    print(report_string)

if __name__ == "__main__":
    parser = get_parser()
    args = parser.parse_args()
    main(args)