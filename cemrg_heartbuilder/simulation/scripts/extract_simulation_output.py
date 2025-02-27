import os
import argparse

from cemrg_heartbuilder.common.json_utils import load_json
from cemrg_heartbuilder.modeling.FourChamberModeler import FourChamberModeler
from cemrg_heartbuilder.simulation.toolbox import get_simulation_dictionary, electrophysiology_output

def get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Create submission files for simulation')

    parser.add_argument('heartFolder', type=str, help='Path to the heart folder')
    parser.add_argument('--simulations-output-folder', '-simulations-output-folder', type=str, help='Path to the output folder')
    parser.add_argument('--num-sims', '-num-sims', type=int, help='Number of simulations to run', default=1)
    parser.add_argument('--scenario', '-scenario', type=int, help='Helps organise simulations, think of it as "attempts"', default=1) 
    parser.add_argument('--sims-folder', '-sims-folder', type=str, help='Path to the simulations folder', default='sims_folder')
    parser.add_argument('--simulation-mesh', '-simulation-mesh', type=str, help='Path to the simulation mesh', default='myocardium_AV_FEC_BB_lvrv')
    
    ep_output_group = parser.add_argument_group('Electrophysiology output')
    ep_output_group.add_argument('--start-sample', '-start-sample', type=int, help='Start sample', default=0)
    ep_output_group.add_argument('--last-sample', '-last-sample', type=int, help='Last sample', default=1)
    ep_output_group.add_argument('--output-file', '-output-file', type=str, help='Output file', default='Y.txt')

    return parser


def main(args) : 
    fourch = FourChamberModeler(args.heartFolder)
    fourch.set_sdir_type('sims', args.sims_folder)
    fourch.set_log_dir(args.simulations_output_folder)
    elempath = fourch.SIMS(f'{args.simulation_mesh}.elem')

    output_dic = get_simulation_dictionary(args.simulations_output_folder, args.scenario, args.num_sims, args.sims_folder)
    sim_output_folder = os.path.join(output_dic['scenario_path'], 'simulations') 
    tags = load_json(os.path.join(output_dic['json_param_path'], 'tags_EP.json'))

    electrophysiology_output(sim_output_folder, elempath, tags, args.start_sample, args.last_sample, args.output_file)

if __name__ == "__main__":
    parser = get_parser()
    args = parser.parse_args()
    main(args)