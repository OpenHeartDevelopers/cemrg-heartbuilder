import os
import argparse

from cemrg_heartbuilder.segmentation.ImageAnalysis import ImageAnalysis
from cemrg_heartbuilder.common.json_utils import load_json

def get_parser():   
    parser = argparse.ArgumentParser(description='To run: python world_to_index.py --input-image PATH --json-world PATH', usage=main.__doc__)
    parser.add_argument("--input-image", "-input-image", type=str, help="Path to image")
    parser.add_argument('--json-geometry', '-json-geometry', type=str, help='Path to json file with geometry information (origin and spacing)')
    parser.add_argument('--output-name', '-output', type=str, help='Name of the output image', default='output.nrrd')

    return parser

def main(args) :
    """
    Pad Image where origin and spacing are extracted from the input image
    USAGE:

    """
    path2points = os.path.dirname(args.input_image)
    image_name = os.path.basename(args.input_image) 

    ima = ImageAnalysis(path2points)
    im = ima.load_sitk_image(os.path.join(path2points, image_name))

    original_o, original_sp = ima.extract_origin_and_spacing(im)
    point_world = load_json(args.json_geometry)

    print(f'Changing origin from {original_o} to {point_world["origin"]}')
    print(f'Changing spacing from {original_sp} to {point_world["spacing"]}')
    
    im.SetOrigin(point_world['origin'])
    im.SetSpacing(point_world['spacing'])

    ima.simple_save_itk(im, os.path.join(path2points, args.output_name))


if __name__ == '__main__' :
    parser = get_parser()
    args = parser.parse_args()
    main(args)
