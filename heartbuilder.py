import argparse 

from cemrg_heartbuilder.simulation.scripts import create_submission_files, extract_simulation_output, create_activation_video, export_to_gif, extract_mechanics_output

def main(args) : 
    if args.task == 'create_submission_files':
        create_submission_files.main(args)
    elif args.task == 'extract_simulation_output':
        extract_simulation_output.main(args)
    elif args.task == 'create_activation_video':
        create_activation_video.main(args)
    elif args.task == 'export_to_gif':
        export_to_gif.main(args)
    elif args.task == 'extract_mechanics_output':
        extract_mechanics_output.main(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    parser = argparse.ArgumentParser( description="Top-level orchestrator for cardiac processing tasks." )

    subparsers = parser.add_subparsers(dest='task', help='Task to run', required=True)
    subparsers.add_parser('create_submission_files', parents=[create_submission_files.get_parser()], add_help=False, description=create_submission_files.get_parser().description)
    subparsers.add_parser('extract_simulation_output', parents=[extract_simulation_output.get_parser()], add_help=False, description=extract_simulation_output.get_parser().description)
    subparsers.add_parser('create_activation_video', parents=[create_activation_video.get_parser()], add_help=False, description=create_activation_video.get_parser().description)
    subparsers.add_parser('export_to_gif', parents=[export_to_gif.get_parser()], add_help=False, description=export_to_gif.get_parser().description)
    subparsers.add_parser('extract_mechanics_output', parents=[extract_mechanics_output.get_parser()], add_help=False, description=extract_mechanics_output.get_parser().description)

    args = parser.parse_args()
    main(args)


    # python heartbuilder.py create_submission_files $THIS_CASE --output-folder $THIS_CASE/simulation_outputs --num-sims 1 --scenario 1 --simulation-mesh myocardium_AV_FEC_BB_lvrv --run-simulations
    # python heartbuilder.py extract_simulation_output $THIS_CASE --simulations-output-folder $THIS_CASE/simulation_outputs --num-sims 1 --scenario 1 --simulation-mesh myocardium_AV_FEC_BB_lvrv
    # python heartbuilder.py create_activation_video $THIS_CASE --simulations-output-folder $THIS_CASE/simulation_outputs --activation-file-num 0 --scenario 1 --simulation-mesh myocardium_AV_FEC_BB_lvrv --opacity 0.8 --num-imgs 60
    # python heartbuilder.py export_to_gif --png-folder $THIS_CASE/simulation_outputs/scenarios/1/simulations --gif-name activation.gif --fps 24
    # python heartbuilder.py extract_mechanics_output --path-to-simulations PATH_TO_SIMULATIONS --path-to-mesh PATH_TO_MESH --path-to-tags PATH_TO_TAGS_LVRV [--time-end TEND] [--simulations-output-folder SIMULATIONS_OUTPUT_FOLDER] [--output-filename OUTPUT_FILENAME] [--guess-tend]