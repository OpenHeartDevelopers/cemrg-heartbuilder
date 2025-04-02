import img
import SimpleITK as sitk

import numpy as np
import nrrd
# import pylab
import json
import os
import argparse

from cemrg_heartbuilder.segmentation.process_handler import pad_image, extract_origin_and_spacing
from cemrg_heartbuilder.segmentation.ImageAnalysis import ImageAnalysis

def main(args) :
    """
    Pad Image where origin and spacing are extracted from the input image
    USAGE:

    """
    # extract_origin_and_spacing(args)
    # args.origin_spacing_json = os.path.join(args.path_to_points, "geometry.json")
    # args.output_name = f'padded_{args.seg_name}'
    # args.is_mri = False
    # args.debug = False
    # pad_image(args)
    ima = ImageAnalysis(args.path_to_points)
    im = ima.load_sitk_image(os.path.join(args.path_to_points, args.seg_name))
    ima.pad_itk(im, args.pad_size, args.pad_size, args.pad_size, 0)
    ima.simple_save_itk(im, os.path.join(args.path_to_points, f'padded_{args.seg_name}'))

if __name__ == '__main__' :
    parser = argparse.ArgumentParser(description='To run: python3 create_myo.py [path_to_points]', usage=main.__doc__)
    parser.add_argument("path_to_points")
    parser.add_argument("--seg-name", "-seg-name", type=str, help="Name of the segmentation file")
    parser.add_argument("--pad-size", "-pad-size", type=int, help="Size of the padding", default=10)
    
    args = parser.parse_args()
    main(args)
