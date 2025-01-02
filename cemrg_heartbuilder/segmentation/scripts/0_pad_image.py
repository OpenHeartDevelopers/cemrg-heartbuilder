import img
import SimpleITK as sitk

import numpy as np
import nrrd
# import pylab
import json
import os
import argparse

from cemrg_heartbuilder.segmentation.process_handler import pad_image

def main(args) :
    """
    Pad Image
    USAGE:

    """
    pad_image(args)

if __name__ == '__main__' :
    parser = argparse.ArgumentParser(description='To run: python3 create_myo.py [path_to_points]', usage=main.__doc__)
    parser.add_argument("path_to_points")
    parser.add_argument("--origin-spacing-json", "-origin-spacing", type=str, required=False, default="", help="Name of the json file containing the origin and spacing")
    parser.add_argument("--seg-name", "-seg-name", type=str, help="Name of the segmentation file")
    parser.add_argument("--output-name", "-output-name", type=str, default='', help="Name of the output file")
    parser.add_argument("--pad-size", "-pad-size", type=int, help="Size of the padding", default=10)
    parser.add_argument("--is-mri", "-mri", action="store_true", help="If the input is MRI")
    parser.add_argument("--debug", "-debug", action="store_true", help="Flag to print debug information")

    optional = parser.add_argument_group('Optional arguments')
    # optional.add_argument("--physical-points", "-physical-points", type=str, help="Name of the physical points file", default="")
    optional.add_argument("--points-json", "-points-json", type=str, help="Name of the points file", default="")
    
    args = parser.parse_args()
    main(args)
