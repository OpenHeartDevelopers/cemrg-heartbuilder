import numpy as np
import pandas as pd
import os
import argparse
import json

from cemrg_heartbuilder.common.json_utils import load_json
from cemrg_heartbuilder.common.ioutils import BasicCommands
from cemrg_heartbuilder.common.MeshtoolWrapper import MeshtoolWrapper

from cemrg_heartbuilder.common.config import configure_logging 
logger = configure_logging(__name__)

SOURCE_LABELS = { "LV" : 2 , "RV" : 103 , "LA" : 104 , "RA" : 105 , "Ao" : 106 , 
                 "PArt" : 107 , "MV" : 201 , "TV" : 202 , "AV" : 203 , "PV" : 204 ,
                 "LPV1" : 205 , "LPV2" : 206 , "RPV1" : 207 , "RPV2" : 208 , "LAA" : 209 ,
                 "SVC" : 210 , "IVC" : 211 , "LAA_ring" : 225 , "SVC_ring" : 226 , "IVC_ring" : 227 ,
                 "LPV1_ring" : 221 , "LPV2_ring" : 222 , "RPV1_ring" : 223 , "RPV2_ring" : 224
                 }

SOURCE_LABELS_SLICER = { "LV" : 2 , "RV" : 15 , "LA" : 16 , "RA" : 17 , "Ao" : 18 , 
                        "PArt" : 19 , "MV" : 20 , "TV" : 21 , "AV" : 22 , "PV" : 23 ,
                        "LPV1" : 24 , "LPV2" : 25 , "RPV1" : 26 , "RPV2" : 27 , "LAA" : 28 ,
                        "SVC" : 29 , "IVC" : 30 , "LAA_ring" : 31 , "SVC_ring" : 32 , "IVC_ring" : 33 ,
                        "LPV1_ring" : 34 ,"LPV2_ring" : 35 ,"RPV1_ring" : 36 ,"RPV2_ring" : 37 
                        }

TARGET_LABELS = { "LV" : 1 , "RV" : 2 , "LA" : 3 , "RA" : 4 , "Ao" : 5 , 
                 "PArt" : 6 , "MV" : 7 , "TV" : 8 , "AV" : 9 , "PV" : 10 , 
                 "LPV1" : 11 , "LPV2" : 12 , "RPV1" : 13 , "RPV2" : 14 , "LAA" : 15 ,
                 "SVC" : 16 , "IVC" : 17 , "LAA_ring" : 18 , "SVC_ring" : 19 , "IVC_ring" : 20 ,
                 "LPV1_ring" : 21 , "LPV2_ring" : 22 , "RPV1_ring" : 23 , "RPV2_ring" : 24
                 }

TO_REPLACE = {
      "original" : SOURCE_LABELS ,
      "mri" : SOURCE_LABELS_SLICER
}

CORRECT_ORDER = [
        "LV", "RV", "LA", "RA", "Ao", "PArt", "MV", "TV", "AV", "PV", 
        "LPV1", "LPV2", "RPV1", "RPV2", "LAA", "SVC", "IVC", 
        "LAA_ring", "SVC_ring", "IVC_ring", "LPV1_ring", "LPV2_ring", 
        "RPV1_ring", "RPV2_ring"
    ]


def simple_read_elem(meshname) : 
      mesh_elem = pd.read_csv(f'{meshname}.elem', sep=" ", header=0, names=['colA','colB','colC','colD','colE','colF'])
      label_col = mesh_elem['colF']
      other_cols = mesh_elem[['colA','colB','colC','colD','colE']]
      return label_col, other_cols

def relabel_mesh_from_json(meshname, json_old, json_new) : 
      log_dir = os.path.join(os.path.dirname(meshname), 'logs')
      bcmd = BasicCommands()
      bcmd.mycp(f'{meshname}.elem', f'{meshname}_old_labels.elem', override=True)

      label_col, other_cols = simple_read_elem(meshname)
      old_labels = load_json(json_old)
      new_labels = load_json(json_new)

      logger.info('Relabelling mesh...')
      for label_key in old_labels.keys() : 
            try : 
                  if old_labels[label_key] == new_labels[label_key] :
                        logger.info(f'[{label_key}] Label already correct')
                        continue

                  logger.info(f'[{label_key}] Replacing {old_labels[label_key]} with {new_labels[label_key]}')
                  label_col.replace(to_replace=old_labels[label_key], value=new_labels[label_key], inplace=True)
            except KeyError :
                  logger.info(f'[{label_key}] label not found in {json_new}')
            
      mesh_elem_no_header = pd.concat([other_cols,label_col],axis=1)
      logger.info('Done')

      new_elem_mesh = save_relabelled_mesh(meshname, mesh_elem_no_header)
      bcmd.mymv(new_elem_mesh, f'{meshname}.elem')

      if os.path.exists(f'{meshname}.vtk') :
            bcmd.myrm(f'{meshname}.vtk')

      logger.info('Converting mesh to VTK...')
      mshtl = MeshtoolWrapper(log_dir=log_dir)
      mshtl.set_log_dir(log_dir)
      mshtl.convert(f'{meshname}', f'{meshname}', ofmt='vtk')


def save_relabelled_mesh(meshname, mesh_elem_no_header):
      logger.info('Saving relabelled mesh...')
      num_elems = str(mesh_elem_no_header.shape[0])
      
      # Combine header and mesh data into a single write operation
      with open(f'{meshname}_new.elem', 'w') as contents:
            contents.write(num_elems + '\n')
            mesh_elem_no_header.to_csv(contents, sep='\t', header=False, index=False)
      
      logger.info('Done')
      return f'{meshname}_new.elem'

def relabel_mesh(args) : 
      heart_folder = args.directory
      log_dir = os.path.join(heart_folder, 'logs')
      mesh=os.path.join(heart_folder, args.input_mesh)
      if args.replace_labels != '':
         with open(args.replace_labels) as f:
            labels_to_replace = json.load(f)
      else :
            labels_to_replace = TO_REPLACE[args.labels_from]

      bcmd = BasicCommands()
      bcmd.mycp(f'{mesh}.elem', f'{mesh}_old_labels.elem', override=False)
      
      logger.info('Reading mesh...')
      label_col, other_cols = simple_read_elem(mesh)
      logger.info('Done')
      
      logger.info('Relabelling mesh...')
      for label in CORRECT_ORDER:
            if label in labels_to_replace:
                  logger.info(f'[{label}] Replacing {labels_to_replace[label]} with {TARGET_LABELS[label]}')
                  label_col.replace(to_replace=labels_to_replace[label], value=TARGET_LABELS[label], inplace=True)
      
      mesh_elem_no_header = pd.concat([other_cols,label_col],axis=1)
      logger.info('Done')
      
      logger.info('Saving relabelled mesh...')
      mesh_elem_no_header.to_csv(mesh+'_no_header.elem',sep='\t',header=False, index=False)
      logger.info('Done')
      
      num_elems = str(mesh_elem_no_header.shape[0])

      with open(f'{mesh}_no_header.elem','r') as contents:
            save = contents.read()
      with open(f'{mesh}_new.elem','w') as contents:
            contents.write(num_elems+' \n')
      with open(f'{mesh}_new.elem','a') as contents:
            contents.write(save)

      logger.info('Cleaning up...')
      bcmd.myrm(f'{mesh}_no_header.elem')
      bcmd.mymv(f'{mesh}_new.elem', f'{mesh}.elem')
      bcmd.myrm(f'{mesh}.vtk')

      logger.info('Converting mesh to VTK...')
      mshtl = MeshtoolWrapper(debug=args.debug, log_dir=log_dir)
      mshtl.set_log_dir(log_dir)
      mshtl.convert(f'{mesh}', f'{mesh}', ofmt='vtk')

def get_tags(labels_to_replace_dict) :
      msg='-tags='
      for label in CORRECT_ORDER:
            if label in labels_to_replace_dict:
                  msg+=f'{str(labels_to_replace_dict[label])}'
                  msg+=',' if label != CORRECT_ORDER[-1] else ''

      return msg

def main(args) : 
      if args.print : 
            labels_to_replace = TO_REPLACE[args.labels_from]
            print(get_tags(labels_to_replace))
            return
      
      relabel_mesh(args)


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

