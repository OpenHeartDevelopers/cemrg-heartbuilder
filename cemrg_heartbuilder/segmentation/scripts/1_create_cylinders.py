#!/usr/bin/env python3
import argparse

from cemrg_heartbuilder.segmentation.process_handler import create_cylinders_general

def get_parser() :
    parser = argparse.ArgumentParser(description='To run: python3 create_cylinders.py [path_to_points]', usage=main.__doc__)
    parser.add_argument("path_to_points")
    parser.add_argument("--points-json", "-pts", type=str, required=False, default="", help="Name of the json file containing the points")
    parser.add_argument("--origin-spacing-json", "-origin-spacing", type=str, required=False, default="", help="Name of the json file containing the origin and spacing")	
    parser.add_argument("--debug", "-debug", action='store_true', help="Print debug messages")

    processing_group = parser.add_argument_group('Processing arguments')
    processing_group.add_argument("--SVC", "-svc", action=argparse.BooleanOptionalAction, default=True, help="Create SVC cylinder")
    processing_group.add_argument("--IVC", "-ivc", action=argparse.BooleanOptionalAction, default=True, help="Create IVC cylinder")
    processing_group.add_argument("--Ao", "-ao", action='store_true', help="Create AO cylinder")
    processing_group.add_argument("--PArt", "-part", action='store_true', help="Create PA cylinder")
    
    optional_group = parser.add_argument_group('Optional arguments')
    optional_group.add_argument("--is-mri", "-mri", action="store_true", help="If the input is MRI")
    optional_group.add_argument("--seg-name", "-seg-name", type=str, default="seg_corrected.nrrd")
    optional_group.add_argument("--physical-points", "-physical-points", action='store_true', help="Points file is in physical coordinates")
    optional_group.add_argument("--mm", "-mm", action='store_true', help="Calculate cylinder with mm units") 

    return parser


def main(args) : 
    """
    Create cylinders for SVC, IVC, Ao, PArt
    """
    create_cylinders_general(args)


if __name__ == '__main__':
    parser = get_parser()
    args = parser.parse_args()
    main(args)