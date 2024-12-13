import numpy as np
import pandas as pd
import os
import argparse
import json

import cemrg_heartbuilder.meshing.relabel_utilities as ru

def main(args) : 
      if args.print : 
            labels_to_replace = ru.TO_REPLACE[args.labels_from]
            print(ru.get_tags(labels_to_replace))
            return
      
      ru.relabel_mesh(args)


if __name__ == '__main__':
      parser = argparse.ArgumentParser(description='To run: python3 relabel_mesh.py [heart_folder]')
      parser.add_argument('-dir', '--directory', type=str, required=True, help='Path to the folder with mesh files') 
      parser.add_argument('-msh', '--input-mesh', type=str, help='Name of the mesh file (No extension)', default='myocardium')
      parser.add_argument('-labels', '--labels-from', type=str, choices=['original', 'mri'], default='original', help='Labels to replace')
      parser.add_argument('-replace-labels', '--replace-labels', type=str, help='File with labels to replace, default empty, uses common segmentation labels', default='')
      parser.add_argument('-print', '--print', action='store_true', help='Print the tags to get from the mesh')
      parser.add_argument("--debug", '-debug', action='store_true', help='Debug mode')
      
      args = parser.parse_args()

      main(args)

