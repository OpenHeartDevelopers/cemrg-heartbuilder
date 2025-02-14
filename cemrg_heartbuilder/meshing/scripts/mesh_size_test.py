import numpy as np
import pandas as pd
import os
import json 
import argparse

from cemrg_heartbuilder.common.MeshtoolWrapper import MeshtoolWrapper
from cemrg_heartbuilder.common.ioutils import BasicCommands
from cemrg_heartbuilder.common.config import configure_logging
from cemrg_heartbuilder.modeling.file_utils import get_ugrid
logger = configure_logging('mesh_preliminary_test')

def compute_surface_area(mesh) -> tuple : 
    total_area = 0.0
    num_cells = mesh.GetNumberOfCells()
    for ix in range(num_cells) : 
        cell = mesh.GetCell(ix)
        total_area += cell.ComputeArea()
    
    return num_cells, total_area

def check_sizes(output_folder, basename='surface_heart_CC') :
    # check number of files called surface_heart_CC.part0.vtk, surface_heart_CC.part1.vtk, etc
    num_parts = 0 
    fname = f'{output_folder}/{basename}.part{num_parts}.vtk'
    tuples_list = []
    while os.path.exists(fname):
        num_parts += 1
        num_cells, tota_area = compute_surface_area(get_ugrid(fname))
        tuples_list.append((os.path.basename(fname), num_cells, tota_area))
        fname = f'{output_folder}/{basename}.part{num_parts}.vtk'
    
    logger.info(f'Found {num_parts} parts:') 
    for name, ncells, area in tuples_list : 
        msg = f'{name} has {ncells} with an area {area}'
        msg += ' [suspiciously low!]' if ncells < 1000 else ''
        logger.info(msg)
        
    if num_parts < 4:
        logger.error('Expected 4 parts! Check your segmentation')

def main(args) :
    check_sizes(args.directory, basename=args.input_mesh)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='To run: python3 relabel_mesh.py [heart_folder]')
    parser.add_argument('-dir', '--directory', type=str, required=True, help='Path to the folder with mesh files') 
    parser.add_argument('-msh', '--input-mesh', type=str, help='Name of the mesh file with parts (No extension)', default='surface_heart_CC')

    args = parser.parse_args()

    main(args)