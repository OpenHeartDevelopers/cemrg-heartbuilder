import os
import random
import string
import sys
import argparse 

from cemrg_heartbuilder.segmentation.parameters import Parameters
from cemrg_heartbuilder.common.CommandRunner import CommandRunner
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

DEFAULT_RESOLUTION = 0.15
DEFAULT_FUZZ = 3.0
DEFAULT_PADDING = 0 

def parse_smoothing_parameter_str(param, size_vector, default_value):
    parameter = [default_value]*size_vector
    if param:
        if type(param) is float or type(param) is int:
            parameter = [param]*size_vector
        elif len(param) == size_vector:
            parameter = param
        else:
            print(f"Parameter must be a single value or a list of {size_vector} values")
            parameter = None
    
    if parameter is None:
        msg = f"Invalid parameter {param}"
        print(msg)
        raise ValueError(msg)
    
    parameter_str = " ".join([str(p) for p in parameter])
    return parameter_str
    
def check_file_exists(file_path):
    if not os.path.exists(file_path):
        print(f"File {file_path} not found")
        raise FileNotFoundError(f"File {file_path} not found")
    else :
        print(f"File {file_path} found")

def main(args) :
    base_dir = args.directory
    inputname = os.path.basename(args.input)
    outputname = os.path.basename(args.output)
    
    input_path = os.path.join(base_dir, inputname)
    output_path = os.path.join(base_dir, outputname)

    log_dir = os.path.join(base_dir, 'logs')
    runner = CommandRunner(debug=args.debug)
    runner.set_log_dir(log_dir)

    if args.no_smoothing:
        #  check smooth file exists
        check_file_exists(output_path)

    else :
        labels_file = args.labels_file 
        params = Parameters(label_file=labels_file)
        params.apply_modifications(getattr(args, 'modify_label', []))

        tags = params.get_smoothing_tags_str()

        resolution = parse_smoothing_parameter_str(args.resolution, 3, DEFAULT_RESOLUTION)
        fuzz = parse_smoothing_parameter_str(args.fuzz, 1, DEFAULT_FUZZ)
        padding = parse_smoothing_parameter_str(args.padding, 3, DEFAULT_PADDING)

        cmd = os.path.join(args.segtools_dir, 'segsmooth')
        check_file_exists(cmd)

        cmd = f"{cmd} -l {tags} --fuzz-factor {fuzz} -r {resolution} --padding {padding} --voxel-units {input_path} {output_path}"
        runner.run_command(cmd, [output_path])

    if args.convert_to_inr:
        cmd = os.path.join(args.segtools_dir, 'segconvert')
        check_file_exists(cmd)

        inr_output = output_path.replace('.nrrd', '.inr')
        cmd = f"{cmd} {output_path} {inr_output}"
        runner.run_command(cmd, [inr_output])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='To run: python3 7_smooth_segmentation.py [heart_folder]')
    parser.add_argument('-dir', '--directory', type=str, required=True, help='Path to the folder with mesh files') 
    parser.add_argument('-i', '--input', type=str, required=True, help='Input segmentation file')
    parser.add_argument('-o', '--output', type=str, required=True, help='Output segmentation file')
    parser.add_argument('-segtools', '--segtools-dir', type=str, required=True, help='Path to segtools executables')
    parser.add_argument('--no-smoothing', '-no-smoothing', action='store_true', help='Do not apply smoothing')
    parser.add_argument("--convert-to-inr", "-inr", action='store_true', help='Convert output to INR format')
    parser.add_argument("--debug", '-debug', action='store_true', help='Debug mode')

    tags_group = parser.add_argument_group('Tags options')
    tags_group.add_argument('-labels-file', '--labels-file', type=str, help='File with labels to replace', default=None)
    tags_group.add_argument("--modify-label", "-modify-label", nargs='*', help="Modify label in the format key=value, e.g., --modify-label SVC_label=5 IVC_label=6 RA_BP_label=10")

    optional_parameters_group = parser.add_argument_group('Optional parameters')
    optional_parameters_group.add_argument('-resolution', '--resolution', type=float, nargs='+', default=DEFAULT_RESOLUTION, help='Resolution of the segmentation')
    optional_parameters_group.add_argument('-fuzz', '--fuzz', type=float, nargs=1, default=DEFAULT_FUZZ, help='Fuzz factor')
    optional_parameters_group.add_argument('-padding', '--padding', type=int, nargs='+', default=DEFAULT_PADDING, help='Padding')
    
    args = parser.parse_args()

    main(args)



    