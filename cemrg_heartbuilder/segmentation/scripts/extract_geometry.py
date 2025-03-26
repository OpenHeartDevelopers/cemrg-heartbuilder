import os
import argparse

from cemrg_heartbuilder.segmentation.process_handler import extract_origin_and_spacing

def get_parser():   
    parser = argparse.ArgumentParser(description='To run: python3 create_myo.py [path_to_points]', usage=main.__doc__)
    parser.add_argument("path_to_points")
    parser.add_argument("--seg-name", "-seg-name", type=str, help="Name of the segmentation file")
    parser.add_argument("--print", "-print", action='store_true', help="Print the origin and spacing")

    return parser

def main(args) :
    """
    Pad Image where origin and spacing are extracted from the input image
    USAGE:

    """
    extract_origin_and_spacing(args)

if __name__ == '__main__' :
    parser = get_parser()
    args = parser.parse_args()
    main(args)
