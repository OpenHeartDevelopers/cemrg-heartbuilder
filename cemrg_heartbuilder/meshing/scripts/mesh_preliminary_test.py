import numpy as np
import pandas as pd
import os
import json 
import argparse

from cemrg_heartbuilder.common.MeshtoolWrapper import MeshtoolWrapper
from cemrg_heartbuilder.common.config import configure_logging
from cemrg_heartbuilder.common.ioutils import BasicCommands
logger = configure_logging('mesh_preliminary_test')

def main(args) : 
    meshing_folder = args.directory 
    log_dir = os.path.join(meshing_folder, 'logs')
    meshname = args.input_mesh
    output_folder = os.path.join(meshing_folder, 'surface_check')

    mshtl = MeshtoolWrapper(debug=args.debug, log_dir=log_dir, meshtool_path='')
    mshtl.set_log_dir(log_dir)

    base_cmds = BasicCommands(debug=args.debug, log_dir=log_dir)
    base_cmds.set_log_dir(log_dir)
    base_cmds.mymkdir(output_folder)

    input_mesh = os.path.join(meshing_folder, meshname)
    output_mesh = os.path.join(output_folder, 'surface_heart')
    
    mshtl.extract_surface(input_mesh, output_mesh, ofmt='carp_txt')

    mshtl.extract_surface(input_mesh, output_mesh, ofmt='vtk')

    mshtl.extract_unreachable(f'{output_folder}/surface_heart.surfmesh', f'{output_folder}/surface_heart_CC', ofmt='vtk')

    # check number of files called surface_heart_CC.part0.vtk, surface_heart_CC.part1.vtk, etc
    num_parts = 0
    while os.path.exists(f'{output_folder}/surface_heart_CC.part{num_parts}.vtk'):
        num_parts += 1
    
    logger.info(f'Found {num_parts} parts')
    if num_parts < 4:
        logger.error('Expected 4 parts! Check your segmentation')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='To run: python3 relabel_mesh.py [heart_folder]')
    parser.add_argument('-dir', '--directory', type=str, required=True, help='Path to the folder with mesh files') 
    parser.add_argument('-msh', '--input-mesh', type=str, help='Name of the mesh file (No extension)', default='heart_mesh')

    parser.add_argument("--debug", '-debug', action='store_true', help='Debug mode')

    args = parser.parse_args()

    main(args)