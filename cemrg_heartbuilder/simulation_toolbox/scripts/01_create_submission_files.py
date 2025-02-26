import os 

from cemrg_heartbuilder.simulation_toolbox.tools import json_to_init
from cemrg_heartbuilder.common.CommandRunner import CommandRunner
from cemrg_heartbuilder.common.ioutils import BasicCommands
from cemrg_heartbuilder.common.json_utils import load_json, save_json
from cemrg_heartbuilder.modeling.FourChamberModeler import FourChamberModeler
from cemrg_heartbuilder.meshing.ModelCreationParameters import DEFAULT_EP_TAGS 
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def main(args) : 
    heartFolder = args.heartFolder
    fourch = FourChamberModeler(heartFolder)
    fourch.set_sdir_type('sims', args.sims_folder)
    
    stim_files = ['fascicles_lv.vtx', 'fascicles_rv.vtx', 'SAN.vtx']
    stimuli = [fourch.SIMS(f) for f in stim_files] # Get the full path to the stimuli files

    output_folder = args.output_folder
    output_folder = os.path.join(output_folder, 'simulation_outputs') if output_folder == heartFolder else output_folder
    scenario_path = os.path.join(output_folder, 'scenarios', f'{args.scenario}')
    json_param_path = os.path.join(scenario_path, 'json_files') 

    bcmd = BasicCommands()
    if not os.path.exists(json_param_path):
        bcmd.mymkdir(json_param_path)

    tag_file = os.path.join(json_param_path, 'tags_EP.json')
    ep_tags_dict = DEFAULT_EP_TAGS.copy()
    if not os.path.exists(tag_file):
        save_json(ep_tags_dict, tag_file)
    else:
        ep_tags_dict = load_json(tag_file)
    
    init_file_path = os.path.join(scenario_path, 'data', 'init_files')
    bcmd.mymkdir(init_file_path)
    init_sims_list = [os.path.join(init_file_path, f'{sim_number}') for sim_number in range(args.num_sims)]

    for sim_number, init_sim_pth in enumerate(init_sims_list):
        logger.info(f"Creating init file for simulation {sim_number}: [{init_sim_pth}]")
        tags_activated = json_to_init(stimuli, tag_file, os.path.join(json_param_path, f'{sim_number}.json'), f'{init_sim_pth}.init')
        logger.info(f"Tags activated: {tags_activated}")
    
    arguments = [fourch.SIMS('myocardium_AV_FEC_BB_lvrv')] # meshname
    arguments.extend(init_sims_list)
    arguments.extend([tags_activated])

    cmd = CommandRunner()
    cmd.set_log_dir(os.path.join(output_folder, 'logs')) 

    command_str = cmd.build_command('ekbatch', arguments)
    
    if not  args.run_simulations:
        logger.info(f"Command to run simulations:\n\t{command_str}")
        return  
    
    cmd.run_command(command_str)
    
    output_sims_folder = os.path.join(scenario_path, 'simulations')
    bcmd.mymkdir(output_sims_folder) 
    for init_sim_pth in init_sims_list:
        bcmd.mymv(f'{init_sim_pth}.dat', output_sims_folder)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='Create submission files for simulation')
    parser.add_argument('heartFolder', type=str, help='Path to the heart folder')
    parser.add_argument('--output-folder', '-output-folder', type=str, help='Path to the output folder')
    parser.add_argument('--num-sims', '-num-sims', type=int, help='Number of simulations to run', default=1)
    parser.add_argument('--scenario', '-scenario', type=int, help='Helps organise simulations, think of it as "attempts"', default=1) 
    parser.add_argument('--sims-folder', '-sims-folder', type=str, help='Path to the simulations folder', default='sims_folder')
    parser.add_argument('--run-simulations', '-run-simulations', action='store_true', help='Run the simulations')
    args = parser.parse_args()
    main(args)