import os
import argparse

from cemrg_heartbuilder.common.json_utils import load_json
from cemrg_heartbuilder.modeling.FourChamberModeler import FourChamberModeler
from cemrg_heartbuilder.simulation.mechanics import passive_output_per_chamber
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Create submission files for simulation')

    parser.add_argument('heartFolder', type=str, help='Path to the heart folder')
    parser.add_argument('--path-to-mesh', '-path-to-mesh', type=str, help='Path to the mesh')
    parser.add_argument('--path-to-tags', '-path-to-tags', type=str, help='Path to the tags')

    return parser

def main(args) : 
    heart_folder = args.heartFolder 
    heart_simulations = args.heart_output_folder
    output_filename = args.output_filename

    

if __name__ == "__main__":
    parser = get_parser()
    args = parser.parse_args()
    main(args)