import os
import argparse 

import cemrg_heartbuilder.modeling.file_utils as fu
import cemrg_heartbuilder.modeling.mesh_utils as mshu

from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)




def main(args):
   task = args.task
   logger.info(f'Attempting task {task}')

   if task == 'vtx2pts': 
      fu.vtx2pts(
        vtx_file=args.vtx_file, 
        pts_file=args.pts_file, 
        output_file=args.output)


if __name__ == "__main__":
   tasks_parent_parser = argparse.ArgumentParser(add_help=False)
   tasks_parent_parser.add_argument('-o', '--output-path', required=True) 

   parser = argparse.ArgumentParser(description="Run specific tasks from this library",formatter_class=argparse.ArgumentDefaultsHelpFormatter)
   subparsers = parser.add_subparsers(dest='task', required=True)

   vtx2pts_parser = subparsers.add_parser('vtx2pts', parents=[tasks_parent_parser], help='Convert VTX to PTS')
   vtx2pts_parser.add_argument('-vtx', '--vtx-file', required=True, help='Path to VTX')
   vtx2pts_parser.add_argument('-pts', '--pts-file', required=True, help='Path to PTS file')

   args = parser.parse_args()
   main(args)
