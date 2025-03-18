import argparse 

from cemrg_heartbuilder.segmentation.scripts import relabel_segmentation

def main(args) : 
    if args.task == 'relabel' or args.task == 'relabel_segmentation':
        relabel_segmentation.main(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    parser = argparse.ArgumentParser( description="Top-level orchestrator for cardiac processing tasks." )

    subparsers = parser.add_subparsers(dest='task', help='Task to run', required=True)
    subparsers.add_parser('relabel', parents=[relabel_segmentation.get_parser()], add_help=False, description=relabel_segmentation.get_parser().description)
    args = parser.parse_args()
    main(args)


    # python optional_scripts.py relabel $THIS_CASE --image-name IMAGE_NAME --json-old PATH_TO_OLD --json-new PATH_TO_NEW --output-name OUTPUT_NAME [-show]
    