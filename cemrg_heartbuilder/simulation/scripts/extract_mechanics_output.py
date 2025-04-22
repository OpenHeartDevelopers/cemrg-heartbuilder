import os
import argparse

from cemrg_heartbuilder.common.json_utils import load_json
from cemrg_heartbuilder.modeling.FourChamberModeler import FourChamberModeler
from cemrg_heartbuilder.simulation.mechanics import passive_output_per_chamber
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

    return parser

def main(args) : 
    # heart_folder = args.heartFolder 
    path_to_simulations = args.path_to_simulations
    path_to_mesh = args.path_to_mesh
    path_to_tags = args.path_to_tags
    time_end = args.time_end
    simulations_output_folder = args.simulations_output_folder
    output_filename = args.output_filename

    if path_to_mesh.endswith('.elem'):
        path_to_mesh = os.path.splitext(path_to_mesh)[0]
    
    tags = load_json(path_to_tags)

    output_folder = os.path.join(path_to_simulations, simulations_output_folder)

    passive_output_per_chamber(output_folder=output_folder, 
                               elem_file=path_to_mesh, 
                               tags=tags, basename="",
                               start_sample=0,
                               end_sample=0,
                               tend=time_end,
                               output_filename=output_filename,
                               last_frame=0)
    

if __name__ == "__main__":
    parser = get_parser()
    args = parser.parse_args()
    main(args)