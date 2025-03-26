import os
import argparse

from cemrg_heartbuilder.segmentation.FourChamberProcess import FourChamberProcess
from cemrg_heartbuilder.segmentation.ImageAnalysis import ImageAnalysis
from cemrg_heartbuilder.segmentation.parameters import Parameters
from cemrg_heartbuilder.common.json_utils import load_json

def get_parser():   
    parser = argparse.ArgumentParser(description='To run: python world_to_index.py --input-image PATH --json-world PATH', usage=main.__doc__)
    parser.add_argument("--input-image", "-input-image", type=str, help="Path to image")
    parser.add_argument('--json-world', '-json-world', type=str, help='Path to json file with world coordinates')

    return parser

def main(args) :
    """
    Pad Image where origin and spacing are extracted from the input image
    USAGE:

    """
    path2points = os.path.dirname(args.input_image)
    image_name = os.path.basename(args.input_image) 
    constants = Parameters()

    ima = ImageAnalysis(path2points)
    im = ima.load_sitk_image(os.path.join(path2points, image_name))
    origin, spacing = ima.extract_origin_and_spacing(im)

    fourch = FourChamberProcess(path2points=path2points, origin_spacing={'origin': origin, 'spacing': spacing}, CONSTANTS=constants)
    point_world = load_json(args.json_world)

    for k in point_world.keys():
        point_index = fourch.world_to_voxel(point_world[k], origin, spacing)
        print(f'World[{k}]: {point_world[k]} -> Index: {point_index}')

if __name__ == '__main__' :
    parser = get_parser()
    args = parser.parse_args()
    main(args)
