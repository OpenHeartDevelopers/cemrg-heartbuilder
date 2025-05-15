import numpy as np
import pandas as pd
import os
import json 
import argparse

from cemrg_heartbuilder.meshing.relabel_utilities import TO_REPLACE, get_tags
from cemrg_heartbuilder.common.MeshtoolWrapper import MeshtoolWrapper
from cemrg_heartbuilder.common.config import configure_logging

logger = configure_logging(__name__)

def main(args) :     
    heart_folder = args.directory
    log_dir = os.path.join(heart_folder, 'logs')
    meshname = args.input_mesh
    if args.replace_labels != '':
         with open(args.replace_labels) as f:
            labels_to_replace = json.load(f)
    else :
        labels_to_replace = TO_REPLACE[args.labels_from]

    if 'standalones' in args.meshtool_path: 
        args.meshtool_path = os.path.dirname(args.meshtool_path)
    
    tags = get_tags(labels_to_replace)
    mshtl = MeshtoolWrapper(debug=args.debug, log_dir=log_dir, meshtool_path=args.meshtool_path)
    mshtl.set_log_dir(log_dir)

    mshtl.extract_mesh(f'{heart_folder}/{meshname}', tags, f'{heart_folder}/myocardium', ifmt='carp_txt')
    mshtl.convert(f'{heart_folder}/myocardium', f'{heart_folder}/myocardium', ofmt='vtk')

    input_mesh = 'myocardium' 
    if args.simplify_topology and mshtl.simplify_topology_available:
        mshtl.simplify_topology(f'{heart_folder}/myocardium', f'{heart_folder}/myocardium_clean', neigh=50, ifmt='carp_txt', ofmt='carp_txt')
        input_mesh = 'myocardium_clean'
    
    # Note: The following lines are commented out as they are not used in the current context
    # mshtl.smooth_mesh(f'{heart_folder}/{input_mesh}', tags, 0.5, f'{heart_folder}/{input_mesh}_smooth', ifmt='carp_txt', ofmt='carp_txt')
    # mshtl.extract_surface(f'{heart_folder}/{input_mesh}_smooth', f'{heart_folder}/whole_surface', ofmt='vtk')
    # mshtl.extract_unreachable(f'{heart_folder}/whole_surface.surfmesh.vtk', f'{heart_folder}/whole_surface_CC', ofmt='vtk')
    
  
if __name__ == '__main__':
      parser = argparse.ArgumentParser(description='To run: python3 relabel_mesh.py [heart_folder]')
      parser.add_argument('-dir', '--directory', type=str, required=True, help='Path to the folder with mesh files') 
      parser.add_argument('-msh', '--input-mesh', type=str, help='Name of the mesh file (No extension)', default='heart_mesh')

      parser.add_argument('-labels', '--labels-from', type=str, choices=['original', 'mri'], default='original', help='Labels to replace')
      parser.add_argument('-replace-labels', '--replace-labels', type=str, help='File with labels to replace, default empty, uses common segmentation labels', default='')
      parser.add_argument('-print', '--print', action='store_true', help='Print the tags to get from the mesh')
      parser.add_argument("--debug", '-debug', action='store_true', help='Debug mode')

      meshtool_group = parser.add_argument_group('Meshtool options')
      meshtool_group.add_argument('-meshtool-path', '--meshtool-path', type=str, help='Path to meshtool', default='')
      meshtool_group.add_argument('-simplify-topology', '--simplify-topology', action='store_true', help='Simplify the topology of the mesh')

      
      args = parser.parse_args()

      main(args)

