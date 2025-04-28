import os
import argparse
import numpy as np

from cemrg_heartbuilder.common.json_utils import load_json
from cemrg_heartbuilder.simulation.mechanics import passive_output_single_sample
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Create submission files for simulation')

    # parser.add_argument('heartFolder', type=str, help='Path to the heart folder')
    parser.add_argument('--path-to-simulations', '-path-to-simulations', type=str, help='Path to the simulations output')
    parser.add_argument('--path-to-mesh', '-path-to-mesh', type=str, help='Path to the mesh')
    parser.add_argument('--path-to-tags', '-path-to-tags', type=str, help='Path to the tags')
    parser.add_argument('--time-end', '-tend', type=int, default=50, help='Time end for the simulation')
    parser.add_argument('--simulations-output-folder', '-simulations-output-folder', type=str, help='Path to the output folder', default='mechanics_outputs')
    parser.add_argument('--output-filename', '-output-filename', type=str, default='Y.txt', help='Output filename')
    parser.add_argument('--guess-tend', '-guess-tend', action='store_true', help='Guess time_end variable (overrides -tend flag)')

    return parser

def main(args) : 
    # heart_folder = args.heartFolder 
    path_to_simulations = args.path_to_simulations
    path_to_mesh = args.path_to_mesh
    path_to_tags = args.path_to_tags
    time_end = args.time_end
    simulations_output_folder = args.simulations_output_folder
    output_filename = args.output_filename

    last_frame = 5

    if path_to_mesh.endswith('.elem'):
        path_to_mesh = os.path.splitext(path_to_mesh)[0]

    if args.guess_tend : 
        path_to_vol_data = os.path.join(path_to_simulations, 'la_endo.vol.dat')
        if os.path.exists(path_to_vol_data) : 
            arr = np.loadtxt(path_to_vol_data) 
            time_end = arr.shape[0] - 1 
            logger.info(f'Time End variable (--time-end) set automatically to: {time_end}')

            if time_end > 50 : 
                logger.warning(f'Check your values are correct! Time End variable is set to {time_end} which is greater than 50. This may be a mistake.')
                last_frame = 4
    
    tags = load_json(path_to_tags)


    Y, mask_output = passive_output_single_sample(output_folder=args.path_to_simulations, 
                               elem_file=path_to_mesh, 
                               tags=tags, 
                               tend=time_end,
                               last_frame=last_frame)
    
    if simulations_output_folder == "" :
        output_folder = path_to_simulations
    else :
        output_folder = os.path.join(path_to_simulations, simulations_output_folder)

    os.makedirs(output_folder, exist_ok=True)
    
    logger.info(f'Saving output file {os.path.join(output_folder, output_filename)}')
    np.savetxt(os.path.join(output_folder, output_filename), Y, fmt="%g")
    np.savetxt(os.path.join(output_folder, 'output_mask.txt'), np.atleast_1d(mask_output), fmt="%d")


if __name__ == "__main__":
    parser = get_parser()
    args = parser.parse_args()
    main(args)
