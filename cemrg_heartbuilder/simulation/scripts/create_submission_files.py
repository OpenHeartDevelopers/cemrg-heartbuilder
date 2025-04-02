import os
import argparse
from cemrg_heartbuilder.simulation.toolbox import create_submission_files, run_ep_simulations, swap_between_binary_and_text
from cemrg_heartbuilder.common.config import configure_logging

logger = configure_logging(__name__)

def get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Create submission files for simulation')

    parser.add_argument('heartFolder', type=str, help='Path to the heart folder')
    parser.add_argument('--output-folder', '-output-folder', type=str, help='Path to the output folder')
    parser.add_argument('--num-sims', '-num-sims', type=int, help='Number of simulations to run', default=1)
    parser.add_argument('--scenario', '-scenario', type=int, help='Helps organise simulations, think of it as "attempts"', default=1) 
    parser.add_argument('--sims-folder', '-sims-folder', type=str, help='Path to the simulations folder', default='sims_folder')
    parser.add_argument('--simulation-mesh', '-simulation-mesh', type=str, help='Path to the simulation mesh', default='myocardium_AV_FEC_BB_lvrv')
    parser.add_argument('--run-simulations', '-run-simulations', action='store_true', help='Run the simulations')

    return parser


def main(args) : 
    
    mesh_path, ext = swap_between_binary_and_text(args.heartFolder, args.sims_folder, f'{args.simulation_mesh}', ext_needed='belem') # by default, the mesh is carp_txt 
    logger.info(f'Using mesh: {mesh_path}')
    
    submission_dic = create_submission_files(args.heartFolder, args.output_folder, args.scenario, args.num_sims, args.sims_folder)
    submission_dic['meshname'] = mesh_path

    run_ep_simulations(submission_dic, args.run_simulations)

    logger.info(f'Submission files created. Use the binary mesh name on your upcoming scripts {os.path.basename(mesh_path)}')

if __name__ == "__main__":
    parser = get_parser()
    args = parser.parse_args()
    main(args)