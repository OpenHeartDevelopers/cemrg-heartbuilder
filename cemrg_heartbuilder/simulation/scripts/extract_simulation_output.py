import os
import argparse

from cemrg_heartbuilder.common.json_utils import load_json
from cemrg_heartbuilder.modeling.FourChamberModeler import FourChamberModeler
from cemrg_heartbuilder.simulation.toolbox import get_simulation_dictionary, electrophysiology_output
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Create submission files for simulation')

    parser.add_argument('heartFolder', type=str, help='Path to the heart folder')
    parser.add_argument('--simulations-output-folder', '-simulations-output-folder', type=str, help='Path to the output folder', default='simulation_outputs')
    parser.add_argument('--num-sims', '-num-sims', type=int, help='Number of simulations to run', default=1)
    parser.add_argument('--scenario', '-scenario', type=int, help='Helps organise simulations, think of it as "attempts"', default=1) 
    parser.add_argument('--sims-folder', '-sims-folder', type=str, help='Path to the simulations folder', default='sims_folder')
    parser.add_argument('--simulation-mesh', '-simulation-mesh', type=str, help='Path to the simulation mesh', default='myocardium_AV_FEC_BB_lvrv')
    
    ep_output_group = parser.add_argument_group('Electrophysiology output')
    ep_output_group.add_argument('--output-filename', '-output-filename', type=str, help='Output filename', default='Y.txt')

    return parser

def check_belem_file(elempath:str) -> bool:
    is_belem = False
    if not os.path.exists(elempath):
        elempath = elempath.replace('.elem', '.belem')
        is_belem = True
        if not os.path.exists(elempath):
            raise FileNotFoundError(f"Could not find the mesh file: {elempath}")
        
    return elempath, is_belem

def main(args) : 
    fourch = FourChamberModeler(args.heartFolder)
    fourch.set_sdir_type('sims', args.sims_folder)
    fourch.set_log_dir(args.simulations_output_folder)
    elempath = fourch.SIMS(f'{args.simulation_mesh}.elem')

    elempath, is_belem = check_belem_file(elempath)
    if is_belem: 
        logger.info(f"Converting belem file to elem file: {elempath}")
        fourch.mw.convert(fourch.SIMS(args.simulation_mesh), fourch.SIMS(args.simulation_mesh), ifmt='carp_bin', ofmt='carp_txt') 
        elempath = fourch.SIMS(f'{args.simulation_mesh}.elem')

    output_dic = get_simulation_dictionary(args.simulations_output_folder, args.scenario, args.num_sims, args.sims_folder)
    sim_output_folder = os.path.join(output_dic['scenario_path'], 'simulations') 
    sim_data_folder = os.path.join(output_dic['scenario_path'], 'data')

    tags = load_json(os.path.join(output_dic['json_param_path'], 'tags_EP.json'))

    tags_modified = tags.copy()
    tags_modified["ventricles"] = [tags_modified["LV"], tags_modified["RV"]]
    tags_modified["fast_endo"] = [tags_modified["FEC_RV"], tags_modified["FEC_SV"]]
    tags_modified["atria"] = [tags_modified["LA"], tags_modified["RA"]]
    tags_modified["bachmann_bundle"] = [tags_modified["BB"]]

    output_path = os.path.join(sim_data_folder, args.output_filename)
    electrophysiology_output(sim_output_folder, elempath, tags_modified, os.listdir(sim_output_folder), output_path)

if __name__ == "__main__":
    parser = get_parser()
    args = parser.parse_args()
    main(args)