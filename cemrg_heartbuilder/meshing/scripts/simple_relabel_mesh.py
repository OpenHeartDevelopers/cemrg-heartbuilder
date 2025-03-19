import numpy as np
import pandas as pd
import os
import argparse
import json

import cemrg_heartbuilder.meshing.relabel_utilities as ru
from cemrg_heartbuilder.common.config import configure_logging
from cemrg_heartbuilder.common.json_utils import save_json, load_json

logger = configure_logging(__name__)

def get_parser(): 
    """
    Simple function to relabel a mesh using old and new label mappings.

    This function processes input arguments to determine the paths for the mesh
    and JSON files containing label mappings. It supports manual label overrides
    by generating custom JSON files if old and new labels are provided directly.
    The function can also print the label mappings before relabeling the mesh.

    Args:
        args: An argparse.Namespace object containing the following attributes:
            - input_mesh: Path to the input mesh file.
            - old_json: Path to the JSON file with old labels.
            - new_json: Path to the JSON file with new labels.
            - old_labels: List of old labels for manual override.
            - new_labels: List of new labels for manual override.
            - print: Boolean flag to print label mappings before relabeling.

    Raises:
        ValueError: If the lengths of old_labels and new_labels do not match.
    """
    parser = argparse.ArgumentParser(description='')
    parser.add_argument('-msh', '--input-mesh', type=str, help='Path of the mesh file (No extension)', required=True)
    parser.add_argument('-old-json', '--old-json', type=str, help='JSON file with old labels', default='')
    parser.add_argument('-new-json', '--new-json', type=str, help='JSON file with new labels', default='')#
    parser.add_argument('-old-labels', '--old-labels', nargs='+', type=int, help='Old labels to replace (overrides JSON file input!)', default=[])
    parser.add_argument('-new-labels', '--new-labels', nargs='+', type=int, help='New labels to replace (overrides JSON file input!)', default=[])
    parser.add_argument('-print', '--print', action='store_true', help='Print the tags to get from the mesh')
    
    return parser

def get_labels_dictionaries(label_list_1, label_list_2) :
    # assumes labels are the right length and order 
    dic_1 = {}
    dic_2 = {}

    # create random keys for the dictionaries
    for i in range(len(label_list_1)) :
        dic_1[i] = label_list_1[i]
        dic_2[i] = label_list_2[i]
    
    return dic_1, dic_2

def main(args) : 
    meshpath = args.input_mesh
    meshdir = os.path.dirname(meshpath)

    old_json = args.old_json
    new_json = args.new_json 

    old_labels = args.old_labels
    new_labels = args.new_labels 

    if old_labels and new_labels :
        if len(old_labels) != len(new_labels) :
            raise ValueError('Old and new labels must have the same length')
        
        logger.info('Manual labels override JSON file inputs!')
        old_labels_dict, new_labels_dict = get_labels_dictionaries(old_labels, new_labels)

        old_json = os.path.join(meshdir, 'custom_old_labels.json') 
        new_json = os.path.join(meshdir, 'custom_new_labels.json')
        save_json(old_labels_dict, old_json)
        save_json(new_labels_dict, new_json)

    if args.print : 
        logger.info('Pritning tags, then exiting...')
        old_j = load_json(old_json)
        new_j = load_json(new_json)

        for k in old_j.keys() : 
            try: 
                logger.info(f'[{k}] {old_j[k]} -> {new_j[k]}')
            except KeyError:
                logger.warning(f'Label {k} not found in [{new_json}] file')
        return

    
    ru.relabel_mesh_from_json(meshname=meshpath, json_old=old_json, json_new=new_json)

if __name__ == '__main__':
    parser = get_parser()    
    args = parser.parse_args()
    main(args)

