import os
import argparse

from cemrg_heartbuilder.simulation.plot_tools import convert_png_folder_to_gif
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Create submission files for simulation')

    parser.add_argument('--png-folder', '-png-folder', type=str, help='Path to the png folder', required=True)
    parser.add_argument('--gif-name', '-gif-name', type=str, help='Name of the gif file', required=True)
    parser.add_argument('--fps', '-fps', type=int, help='Frames per second', default=24)
    
    return parser


def main(args) : 
    logger.info(f'Exporting png files from {args.png_folder} to gif {args.gif_name}...')
    convert_png_folder_to_gif(args.png_folder, os.path.join(args.png_folder, args.gif_name), args.fps)
    

if __name__ == "__main__":
    parser = get_parser()
    args = parser.parse_args()
    main(args)