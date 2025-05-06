import os
import argparse

from cemrg_heartbuilder.common.json_utils import load_json
from cemrg_heartbuilder.modeling.FourChamberModeler import FourChamberModeler
from cemrg_heartbuilder.simulation.toolbox import electrophysiology_output, basic_swap_between_binary_and_text
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Create submission files for simulation')

    parser.add_argument('--simulation-output-folder', '-simulation-output-folder', type=str, help='Path to the output folder', required=True)
    parser.add_argument('--simulation-mesh', '-simulation-mesh', type=str, help='Path to the simulation mesh', required=True)
    parser.add_argument('--tags-file', '-tags-file', type=str, help='Path to the tags file', required=True)
    parser.add_argument('--dat-files', '-dat-files', nargs='+', type=str, help='List of dat files', required=True)
    parser.add_argumnet('--output-filename', '-output-filename', type=str, help='Output filename', default='Y.txt')
    
    ep_output_group = parser.add_argument_group('Electrophysiology output')
    ep_output_group.add_argument('--output-filename', '-output-filename', type=str, help='Output filename', default='Y.txt')

    return parser



def main(args) : 
    elempath, ext = basic_swap_between_binary_and_text(args.simulation_mesh, ext_needed='elem') # by default, the mesh is carp_txt
    tags = load_json(args.tags_file)

    tags_modified = tags.copy()
    tags_modified["ventricles"] = [tags_modified["LV"], tags_modified["RV"]]
    tags_modified["fast_endo"] = [tags_modified["FEC_RV"], tags_modified["FEC_SV"]]
    tags_modified["atria"] = [tags_modified["LA"], tags_modified["RA"]]
    tags_modified["bachmann_bundle"] = [tags_modified["BB"]]

    output_path = os.path.join(args.simulation_output_folder, args.output_filename)
    electrophysiology_output(args.simulation_output_folder, f'{elempath}.{ext}', tags_modified, args.dat_files, output_path)

if __name__ == "__main__":
    parser = get_parser()
    args = parser.parse_args()
    main(args)