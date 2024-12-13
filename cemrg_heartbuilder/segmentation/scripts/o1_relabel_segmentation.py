import os
import argparse 

from cemrg_heartbuilder.segmentation.ImageAnalysis import ImageAnalysis

def main(args) :
    heart_folder = args.directory
    image_name = args.image_name

    output_name = args.output_name if args.output_name else image_name.split('.')[0] + '_relabelled.nrrd'

    old_labels = args.json_old
    new_labels = args.json_new

    ima = ImageAnalysis(heart_folder) 
    fixed = ima.exchange_labels_form_json(image_name, old_labels, new_labels)
    ima.simple_save_itk(fixed, output_name)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='To run: python3 o1_relabel_segmentation.py [heart_folder]')
    parser.add_argument('-dir', '--directory', type=str, required=True, help='Path to the folder with image files') 
    parser.add_argument('-img', '--image-name', type=str, required=True, help='Name of the image file') 
    parser.add_argument('-json-old', '--json-old', type=str, required=True, help='JSON file with old labels') 
    parser.add_argument('-json-new', '--json-new', type=str, required=True, help='JSON file with new labels') 
    parser.add_argument('-output', '--output-name', type=str, help='Name of the output image file', default='') 

    args = parser.parse_args()

    main(args)