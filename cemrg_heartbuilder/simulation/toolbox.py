import os
import numpy as np
from cemrg_heartbuilder.common.json_utils import load_json, set_default_json_if_not_found
from cemrg_heartbuilder.common.ioutils import BasicCommands
from cemrg_heartbuilder.meshing.ModelCreationParameters import DEFAULT_EP_VELOCITIES, DEFAULT_EP_TAGS
from cemrg_heartbuilder.modeling.FourChamberModeler import FourChamberModeler
from cemrg_heartbuilder.modeling.file_utils import read_elem 
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def write_region_tags(f, tag_names, cv_name, k_name, tags, params, return_tags_list):
    for tag_name in tag_names:
        tag_value = int(tags[tag_name])
        cv_value = float(params["EP"][cv_name])
        k_value = float(params["EP"][k_name])
        f.write(f'{tag_value} {cv_value} {cv_value * k_value} {cv_value * k_value}\n')
        # f.write('%d %f %f %f\n' % (tag_value, cv_value, cv_value * k_value, cv_value * k_value))
        return_tags_list.append(str(tag_value))

def json_to_init(stimuli:str, tag_file:str, json_param_file:str, init_filename:str) : 
    
    tags = load_json(tag_file) # Read tags
    params = load_json(json_param_file, DEFAULT_EP_VELOCITIES) # Read CVs

    tags_ventricles_names = ["LV", "RV"]
    CV_ventricle_name = "CV_ventricles"
    k_ventricles_name = "k_ventricles"

    tags_FEC_names = ["FEC_LV", "FEC_RV", "FEC_SV"]
    k_FEC_name = "k_FEC"

    tags_atria_names = ["LA", "RA"]
    CV_atria_name = "CV_atria"
    k_atria_name = "k_atria"

    tags_bachmann_names = ["BB"]
    k_BB_name = "k_BB"

    vtx = []
    nVtx = 0

    for vtxFile in stimuli:
        temp = np.loadtxt(vtxFile, dtype=int, skiprows=2, ndmin=1)
        vtx.append(temp)
        nVtx += temp.shape[0]

    # write .init file
    with open(init_filename,'w') as f:
        # header
        f.write('vf:0 vs:0 vn:0 vPS:0\n') # Default properties for tags not specified
        f.write('retro_delay:0 antero_delay:0\n') # If there's no 1D purkinje system, it's ignored.
        # number of stimuli and regions
        f.write('%d %d\n' % (int(nVtx), int(len(tags_ventricles_names)) + len(tags_FEC_names) + len(tags_atria_names) + len(tags_bachmann_names)))
        # stimulus
        for i in range(len(vtx)):
            if len(vtx[i]) == 1:
                f.write('%d %f\n' % (vtx[i], 0))
            else:
                for n in vtx[i]:
                    f.write('%d %f\n' % (int(n), 0))

        return_tags_list = []
        # ek regions
        write_region_tags(f, tags_ventricles_names, CV_ventricle_name, k_ventricles_name, tags, params, return_tags_list)
        write_region_tags(f, tags_FEC_names, CV_ventricle_name, k_FEC_name, tags, params, return_tags_list)
        write_region_tags(f, tags_atria_names, CV_atria_name, k_atria_name, tags, params, return_tags_list)
        write_region_tags(f, tags_bachmann_names, CV_atria_name, k_BB_name, tags, params, return_tags_list)

    return ','.join(return_tags_list)  # No need to remove the first comma manually

def get_simulation_dictionary(output_folder:str, scenario=1, num_sims=1, sims_folder='sims_folder') :
    scenario_path = os.path.join(output_folder, 'scenarios', f'{scenario}')
    json_param_path = os.path.join(scenario_path, 'json_files') 

    bcmd = BasicCommands()
    if not os.path.exists(json_param_path):
        bcmd.mymkdir(json_param_path)
    
    init_file_path = os.path.join(scenario_path, 'data', 'init_files')
    bcmd.mymkdir(init_file_path)
    init_sims_list = [os.path.join(init_file_path, f'{sim_number}') for sim_number in range(num_sims)]

    output_dic = {
        'output_folder': output_folder,
        'scenario': scenario,
        'num_sims': num_sims,
        'sims_folder': sims_folder,
        'scenario_path': scenario_path,
        'json_param_path': json_param_path,
        'init_sims_list': init_sims_list
    }

    return output_dic

def create_submission_files(heartFolder:str, output_folder:str, scenario=1, num_sims=1, sims_folder='sims_folder') :
    fourch = FourChamberModeler(heartFolder)
    fourch.set_sdir_type('sims', sims_folder)
    
    stim_files = ['fascicles_lv.vtx', 'fascicles_rv.vtx', 'SAN.vtx']
    stimuli = [fourch.SIMS(f) for f in stim_files] # Get the full path to the stimuli files

    output_folder = os.path.join(output_folder, 'simulation_outputs') if output_folder == heartFolder else output_folder
    fourch.set_log_dir(os.path.join(output_folder, 'logs'))

    output_dic = get_simulation_dictionary(output_folder, scenario, num_sims, sims_folder)
    json_param_path = output_dic['json_param_path'] 
    init_sims_list = output_dic['init_sims_list']

    tag_file = os.path.join(json_param_path, 'tags_EP.json')
    set_default_json_if_not_found(tag_file, DEFAULT_EP_TAGS)

    for sim_number, init_sim_pth in enumerate(init_sims_list):
        logger.info(f"Creating init file for simulation {sim_number}: [{init_sim_pth}]")
        tags_activated = json_to_init(stimuli, tag_file, os.path.join(json_param_path, f'{sim_number}.json'), f'{init_sim_pth}.init')
        logger.info(f"Tags activated: {tags_activated}")
    
    output_dic['heartFolder'] = heartFolder
    output_dic['tag_file'] = tag_file
    output_dic['tags_activated'] = tags_activated

    return output_dic

def run_ep_simulations(submission_dic:dict, run_simulations:bool) :
    init_sims_list = submission_dic['init_sims_list']
    scenario_path = submission_dic['scenario_path']
    
    fourch = FourChamberModeler(submission_dic['heartFolder'])
    fourch.set_sdir_type('sims', submission_dic['sims_folder'])
    fourch.set_log_dir(os.path.join(submission_dic['output_folder'], 'logs'))

    arguments = [fourch.SIMS(submission_dic['meshname'])] # meshname
    arguments.extend(init_sims_list)
    arguments.extend([submission_dic['tags_activated']])

    if not run_simulations:
        command_str = fourch.carp_runner.build_command('ekbatch', arguments)
        logger.info(f"Command to run simulations:\n\t{command_str}")
        return  
    
    fourch.carp_runner.w_ekbatch(fourch.SIMS('myocardium_AV_FEC_BB_lvrv'), ' '.join(init_sims_list), submission_dic['tags_activated'])
    
    output_sims_folder = os.path.join(scenario_path, 'simulations')
    fourch.bcmd.mymkdir(output_sims_folder) 
    for init_sim_pth in init_sims_list:
        init_sim_file = init_sim_pth.split('/')[-1]
        fourch.bcmd.mymv(f'{init_sim_pth}.dat', os.path.join(output_sims_folder, f'{init_sim_file}.dat'))


def electrophysiology_output(simulation_output_folder, elem_file, tags, start_sample=0, last_sample=1, output_file='Y.txt'):

    logger.info('Reading mesh elem file...')
    elem = read_elem(elem_file, 'Tt', tags=True)
    # elem = np.loadtxt(elem_file,dtype=int,usecols=[1,2,3,4,5],skiprows=1)
     
    V_EIDX = np.where(np.isin(elem[:,-1],tags["ventricles"]+tags["fast_endo"])==1)[0] # fast_endo is the same as FEC in the tags
    A_EIDX = np.where(np.isin(elem[:,-1],tags["atria"]+tags["bachmann_bundle"])==1)[0] # bachmann_bundle is the same as BB in the tags

    V_VTX = np.unique(elem[V_EIDX,0:4].flatten())
    A_VTX = np.unique(elem[A_EIDX,0:4].flatten())

    output = np.zeros((last_sample-start_sample+1,2))

    count = 0
    for i in range(start_sample, last_sample + 1):
        logger.info(f'Computing output for {i}.dat...')
        
        dat_file = os.path.join(simulation_output_folder, f'{i}.dat')
        if not os.path.exists(dat_file):
            logger.warning(f"File {dat_file} not found. Skipping...")
            continue

        AT = np.loadtxt(dat_file, dtype=float)
        if np.min(AT[V_VTX]) < 0:
            raise Exception("The ventricles contain a negative activation time.")
        if np.min(AT[A_VTX]) < 0:
            raise Exception("The atria contain a negative activation time.")
            
        output[count, 0] = np.max(AT[A_VTX]) - np.min(AT[A_VTX])
        output[count, 1] = np.max(AT[V_VTX]) - np.min(AT[V_VTX])
        count += 1

    np.savetxt(output_file,output,fmt="%g")