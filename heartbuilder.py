import argparse 

from cemrg_heartbuilder.simulation.scripts import create_submission_files, extract_simulation_output

def main(args) : 
    if args.task == 'create_submission_files':
        create_submission_files.main(args)
    elif args.task == 'extract_simulation_output':
        extract_simulation_output.main(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    parser = argparse.ArgumentParser( description="Top-level orchestrator for cardiac processing tasks." )

    subparsers = parser.add_subparsers(dest='task', help='Task to run', required=True)
    subparsers.add_parser('create_submission_files', parents=[create_submission_files.get_parser()], add_help=False, description=create_submission_files.get_parser().description)
    subparsers.add_parser('extract_simulation_output', parents=[extract_simulation_output.get_parser()], add_help=False, description=extract_simulation_output.get_parser().description)

    args = parser.parse_args()
    main(args)