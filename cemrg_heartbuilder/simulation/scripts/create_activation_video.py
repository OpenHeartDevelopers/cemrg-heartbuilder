import os
import argparse

from cemrg_heartbuilder.common.json_utils import load_json
from cemrg_heartbuilder.modeling.FourChamberModeler import FourChamberModeler
from cemrg_heartbuilder.simulation.plot_tools import make_activation_video
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Create submission files for simulation')

    parser.add_argument('heartFolder', type=str, help='Path to the heart folder')
    parser.add_argument('--simulations-output-folder', '-simulations-output-folder', type=str, help='Path to the output folder', default='simulation_outputs')
    parser.add_argument('--activation-file-num', '-activation-file-num', type=int, help='Activation file number', default=0)
    parser.add_argument('--scenario', '-scenario', type=int, help='Helps organise simulations, think of it as "attempts"', default=1) 
    parser.add_argument('--sims-folder', '-sims-folder', type=str, help='Path to the simulations folder', default='sims_folder')
    parser.add_argument('--simulation-mesh', '-simulation-mesh', type=str, help='Path to the simulation mesh', default='myocardium_AV_FEC_BB_lvrv')
    parser.add_argument('--camera-settings', '-camera-settings', type=str, help='Path to the camera settings file', default=None)

    optional_args_group = parser.add_argument_group('Optional arguments')
    optional_args_group.add_argument('--override-activation-file', '-override-activation-file', type=str, help='Output folder', default=None)

    video_settings_group = parser.add_argument_group('Video settings group')
    video_settings_group.add_argument('--inactive-color', '-inactive-color', type=str, help='Inactive color', default='lightgray')
    video_settings_group.add_argument('--active-color', '-active-color', type=str, help='Active color', default='firebrick')
    video_settings_group.add_argument('--view', '-view', type=str, help='View', default='anterior')
    video_settings_group.add_argument('--opacity', '-opacity', type=float, help='Opacity', default=1.0)
    video_settings_group.add_argument('--num-imgs', '-num-imgs', type=int, help='Number of images', default=100)


    return parser


def main(args) : 
    fourch = FourChamberModeler(args.heartFolder)
    fourch.set_sdir_type('sims', args.sims_folder)
    fourch.set_log_dir(fourch.HEART('video'))
    meshpath = fourch.SIMS(args.simulation_mesh)

    if args.override_activation_file:
        activation_file = args.override_activation_file
    else:
        activation_file = os.path.join(fourch.HEART(args.simulations_output_folder), 'scenarios', f'{args.scenario}', 'simulations' , f'{args.activation_file_num}.dat')

    logger.info(f'Creating activation video for {activation_file}...')
    make_activation_video(meshpath, activation_file, fourch.HEART('video'), args.camera_settings, args.inactive_color, args.active_color, args.view, args.opacity, args.num_imgs)
    

if __name__ == "__main__":
    parser = get_parser()
    args = parser.parse_args()
    main(args)