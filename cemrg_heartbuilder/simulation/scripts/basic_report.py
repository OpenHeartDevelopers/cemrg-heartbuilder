import os
import argparse
import numpy as np

from cemrg_heartbuilder.common.json_utils import load_json
from cemrg_heartbuilder.common.ioutils import find_file_in_folder
from cemrg_heartbuilder.common.MeshtoolWrapper import MeshtoolWrapper

from cemrg_heartbuilder.modeling.file_utils import read_elem
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

TAGS = {
    'LV' : ['LV'],
    'RV' : ['RV'],
    'ventricles' : ['LV', 'RV', 'FEC', 'FEC_RV', 'FEC_SV'],
    'LA' : ['LA'],
    'RA' : ['RA'],
    'atria' : ['LA', 'RA', 'BB']
}

def check_file_exists(full_file_path):
    if not os.path.isfile(full_file_path):
        msg = f"File {full_file_path} does not exist."
        logger.error(msg)
        raise Exception(msg)
    
def check_dir_exists(full_dir_path):
    if not os.path.isdir(full_dir_path):
        msg = f"Directory {full_dir_path} does not exist."
        logger.error(msg)
        raise Exception(msg)

def get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Create submission files for simulation')
   
    parser.add_argument('--path-to-mesh', '-path-to-mesh', type=str, help='Path to the mesh (elem file)')
    parser.add_argument('--path-to-tags', '-path-to-tags', type=str, help='Path to the tags')

    parser.add_argument('--ep-folder', '-ep-folder', type=str, help='Path to the EP folder', required=True, default=None)
    parser.add_argument('--mechanics-folder', '-mechanics-folder', type=str, help='Path to the mechanics folder', required=True, default=None)

    parser.add_argument('--case-name', '-case-name', type=str, help='Case name', default=None)
    parser.add_argument('--append-output-to', '-append-output-to', type=str, help='Append output to file', default=None)

    parser.add_argument('--base-folder', '-base-folder', type=str, help='Base folder for the output', default=None)

    return parser

def main(args) : 
    base_folder = args.base_folder

    mesh_path = args.path_to_mesh
    tags_file = args.path_to_tags
    ep_folder = args.ep_folder
    mechanics_folder = args.mechanics_folder
    
    if base_folder is not None:
        mesh_path = os.path.join(base_folder, mesh_path)
        tags_file = os.path.join(base_folder, tags_file)
        ep_folder = os.path.join(base_folder, ep_folder)
        mechanics_folder = os.path.join(base_folder, mechanics_folder)
    
    if not mesh_path.endswith('.elem'):
        if os.path.exists(f'{mesh_path}.elem'): 
            mesh_path = f'{mesh_path}.elem'
    
        elif os.path.exists(f'{mesh_path}.belem'):
            mesh_path = f'{mesh_path}.belem'
            logger.info('Converting mesh from .belem to .elem')
            mesh_path_no_ext = mesh_path[:-6]
            msht = MeshtoolWrapper()
            msht.set_log_dir(os.path.dirname(mesh_path))
            msht.convert(mesh_path_no_ext, mesh_path_no_ext, ifmt='carp_bin', ofmt='carp_txt') 
            mesh_path = f'{mesh_path_no_ext}.elem'
        else:
            logger.error(f'Could not find mesh file {mesh_path}')
            return

    check_file_exists(mesh_path)
    check_file_exists(tags_file)
    check_dir_exists(ep_folder)
    check_dir_exists(mechanics_folder)
    
    tags = load_json(tags_file)
    try: 
        print(tags['FEC'])
    except KeyError:
        tags['FEC'] = tags['FEC_LV']

    try: 
        print(tags['BB'])
    except KeyError:
        tags['BB'] = tags['bachmann_bundle']

    
    elem = read_elem(mesh_path)
    elem_tags = elem[:, -1]
    n_elem_dict_aux = {
        "LV" : 0,
        "RV" : 0,
        "FEC_LV" : 0, 
        "FEC_RV" : 0, 
        "FEC_SV" : 0, 
        "LA" : 0,
        "RA" : 0,
        "BB" : 0
    }
    for key, value in TAGS.items() : 
        for tag in value:
            n_elem_dict_aux[key] += np.sum(elem_tags == tags[tag])

    n_elem_dict = {
        'LV' : n_elem_dict_aux["LV"],
        'RV' : n_elem_dict_aux["RV"],
        'ventricles' : n_elem_dict_aux["LV"] + n_elem_dict_aux["FEC_LV"] + n_elem_dict_aux["FEC_RV"] + n_elem_dict_aux["FEC_SV"], 
        'LA' : n_elem_dict_aux["LA"],
        'RA' : n_elem_dict_aux["RA"],
        'atria' : n_elem_dict_aux["LA"] + n_elem_dict_aux["RA"] + n_elem_dict_aux["BB"]
    }
    if args.case_name is not None:
        case_name = args.case_name
    else : 
        logger.info(f'Gueessing case name from mesh path: {mesh_path}')
        case_name = os.path.dirname(mesh_path).split('/')[-1]

    activation_file = find_file_in_folder(ep_folder, 'Y.txt')
    if not activation_file:
        logger.error('Could not find activation file')
        activation_data = [np.nan] * 6
    else :
        activation_data = np.loadtxt(activation_file, dtype=float) # LV_TAT, RV_TAT, V_TAT, LA_TAT, RA_TAT, A_TAT
    
    mechanics_file = find_file_in_folder(mechanics_folder, 'Y.txt')
    if not activation_file:
        logger.error('Could not find activation file')
        mechanics_data = [np.nan] * 10        
    else : 
        # Vol_LV, Vol_RV, Vol_LA, Vol_RA, dVol_LV, dVol_RV, dVol_LA, dVol_RA, MEAN_STRAINS(LV, RV, LA, RA, V, A), MAX_STRAINS(LV, RV, LA, RA, V, A)
        mechanics_data = np.loadtxt(mechanics_file, dtype=float) 

    report_tuple = (case_name,n_elem_dict["ventricles"],n_elem_dict["atria"],
                    activation_data[1], activation_data[0], activation_data[2], 
                    activation_data[3], activation_data[4], activation_data[5], 
                    mechanics_data[0], mechanics_data[1], mechanics_data[2], mechanics_data[3],
                    mechanics_data[4], mechanics_data[5], mechanics_data[6], mechanics_data[7],
                    mechanics_data[8], mechanics_data[9], mechanics_data[10], mechanics_data[11], mechanics_data[12], mechanics_data[13], 
                    mechanics_data[14], mechanics_data[15], mechanics_data[16], mechanics_data[17], mechanics_data[18], mechanics_data[19])

    
    report_string = ','.join([str(x) for x in report_tuple])

    if args.append_output_to:
        write_type = 'w' if not os.path.exists(args.append_output_to) else 'a'
        with open(args.append_output_to, write_type) as f:
            if write_type == 'w' : 
                title = 'Case,N_Ventricles,N_Atria,LV_TAT,RV_TAT,V_TAT,LA_TAT,RA_TAT,A_TAT,'
                title += 'Vol_LV,Vol_RV,Vol_LA,Vol_RA,'
                title += 'delta_Vol_LV,delta_Vol_RV,delta_Vol_LA,delta_Vol_RA,'
                title += 'STRAINS_LV,STRAINS_RV,STRAINS_LA,STRAINS_RA,STRAINS_V,STRAINS_A,'
                title += 'MAX_STRAINS_LV,MAX_STRAINS_RV,MAX_STRAINS_LA,MAX_STRAINS_RA,MAX_STRAINS_V,MAX_STRAINS_A'
                f.write(f'{title}\n')
            f.write(report_string + '\n')
    
    logger.info(report_string)

if __name__ == "__main__":
    parser = get_parser()
    args = parser.parse_args()
    main(args)

    
