import argparse
from cemrg_heartbuilder.simulation.toolbox import create_submission_files, run_ep_simulations, check_for_binary_mesh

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
    
    submission_dic = create_submission_files(args.heartFolder, args.output_folder, args.scenario, args.num_sims, args.sims_folder)
    submission_dic['meshname'] = check_for_binary_mesh(args.simulation_mesh)

    run_ep_simulations(submission_dic, args.run_simulations)

if __name__ == "__main__":
    parser = get_parser()
    args = parser.parse_args()
    main(args)