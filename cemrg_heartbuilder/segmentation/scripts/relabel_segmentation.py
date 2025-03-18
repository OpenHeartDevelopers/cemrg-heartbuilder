import os
import argparse 

from cemrg_heartbuilder.segmentation.ImageAnalysis import ImageAnalysis
from cemrg_heartbuilder.common.config import configure_logging 
from cemrg_heartbuilder.common.json_utils import load_json


logger = configure_logging(__name__)

def get_parser():
    parser = argparse.ArgumentParser(description='To run: python3 o1_relabel_segmentation.py [heart_folder]')
    parser.add_argument('-dir', '--directory', type=str, required=True, help='Path to the folder with image files') 
    parser.add_argument('-img', '--image-name', type=str, required=True, help='Name of the image file') 
    parser.add_argument('-json-old', '--json-old', type=str, required=True, help='JSON file with old labels') 
    parser.add_argument('-json-new', '--json-new', type=str, required=True, help='JSON file with new labels') 
    parser.add_argument('-output', '--output-name', type=str, help='Name of the output image file', default='') 
    parser.add_argument('-show', '--show', action='store_true', help='Show the labels to be exchanged, then exits')

    return parser

def main(args) :
    heart_folder = args.directory
    image_name = args.image_name

    output_name = args.output_name if args.output_name else image_name.split('.')[0] + '_relabelled.nrrd'

    input_path = os.path.join(heart_folder, image_name)
    output_path = os.path.join(heart_folder, output_name)

    old_labels = args.json_old
    new_labels = args.json_new

    if args.show:
        old_labels = load_json(old_labels)
        new_labels = load_json(new_labels)
        for k, v in old_labels.items():
            logger.info(f'[{k}] {v} -> {new_labels[k]}')
        return 

    ima = ImageAnalysis(heart_folder) 
    logger.info(f'Loading image from {input_path}')
    im = ima.load_sitk_image(input_path)
    logger.info(f'Exchanging labels...') 
    fixed = ima.exchange_labels_form_json(im, old_labels, new_labels)

    logger.info(f'Saving image to {output_path}')
    ima.simple_save_itk(fixed, output_path)

if __name__ == '__main__':
    parser = get_parser()
    args = parser.parse_args()

    main(args)