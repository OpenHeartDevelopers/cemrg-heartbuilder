import numpy as np
import pandas as pd
import os
import json 
import argparse

from cemrg_heartbuilder.common.MeshtoolWrapper import MeshtoolWrapper
from cemrg_heartbuilder.common.ioutils import BasicCommands 
from cemrg_heartbuilder.meshing.relabel_utilities import  simple_read_elem

def main(args) :     
    heart_folder = args.directory   
    meshname = args.input_mesh
    
    label_col, _ = simple_read_elem(os.path.join(heart_folder, meshname))
    labels_in_mesh = np.unique(label_col)

    bcmd = BasicCommands()
    bcmd.make_tmp(heart_folder)
    tmp_folder = os.path.join(heart_folder, 'tmp')

    log_dir = os.path.join(heart_folder, 'logs')
    mshtl = MeshtoolWrapper(debug=args.debug, log_dir=log_dir)
    mshtl.set_log_dir(log_dir)
    
    for label in labels_in_mesh:
        print(f"Label {label} found in mesh")
        tags_str = f'-tags={label}'
        mshtl.extract_mesh(os.path.join(heart_folder, meshname), tags_str, os.path.join(tmp_folder, f'label_{label}'), ifmt='carp_txt')
        mshtl.convert(os.path.join(tmp_folder, f'label_{label}'), os.path.join(tmp_folder, f'label_{label}'), ofmt='vtk')
  
if __name__ == '__main__':
      parser = argparse.ArgumentParser(description='To run: python3 relabel_mesh.py [heart_folder]')
      parser.add_argument('-dir', '--directory', type=str, required=True, help='Path to the folder with mesh files') 
      parser.add_argument('-msh', '--input-mesh', type=str, help='Name of the mesh file (No extension)', default='heart_mesh')
      parser.add_argument("--debug", '-debug', action='store_true', help='Debug mode')
      
      args = parser.parse_args()

      main(args)

