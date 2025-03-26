import os
import argparse

from cemrg_heartbuilder.segmentation.ImageAnalysis import ImageAnalysis, ORIENT_CHOICES
from cemrg_heartbuilder.common.config import configure_logging 

logger = configure_logging(__name__)
def get_parser():   
    parser = argparse.ArgumentParser(description='To run: python world_to_index.py --input-image PATH --json-world PATH', usage=main.__doc__)
    parser.add_argument("--input-image", "-input-image", type=str, help="Path to image")
    parser.add_argument('--orientation', '-orientation', type=str, choices=ORIENT_CHOICES, help='Orientation of the image')
    parser.add_argument('--output-name', '-output', type=str, help='Name of the output image', default='')

    return parser

def main(args) :
    """
    Pad Image where origin and spacing are extracted from the input image
    USAGE:

    """
    path2points = os.path.dirname(args.input_image)
    image_name = os.path.basename(args.input_image) 
    orientation = args.orientation
    output_name = args.output_name if args.output_name else f'{orientation}_{image_name}'

    ima = ImageAnalysis(path2points)
    logger.info(f'Loading image {image_name}')
    im = ima.load_sitk_image(os.path.join(path2points, image_name))

    logger.info(f'Reorienting image to {orientation}')
    out_im = ima.reorient_image(im, orientation)

    logger.info(f'Saving image to {output_name}')
    ima.simple_save_itk(out_im, os.path.join(path2points, output_name))


if __name__ == '__main__' :
    parser = get_parser()
    args = parser.parse_args()
    main(args)
