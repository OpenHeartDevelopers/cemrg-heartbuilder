import os
import numpy as np
from cemrg_heartbuilder.common.json_utils import load_json, set_default_json_if_not_found
from cemrg_heartbuilder.common.ioutils import BasicCommands
from cemrg_heartbuilder.meshing.ModelCreationParameters import DEFAULT_EP_VELOCITIES, DEFAULT_EP_TAGS
from cemrg_heartbuilder.modeling.FourChamberModeler import FourChamberModeler
from cemrg_heartbuilder.common.MeshtoolWrapper import MeshtoolWrapper
from cemrg_heartbuilder.modeling.file_utils import read_elem 
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

MAX_AT = 1000
MAX_PROBLEMATIC_VTX = 100
PROBLEMATIC_VTX_RANGE = [0.001, 0.005]

def get_vtx_eidx(elem, tags, tag_keys: list) -> tuple: 
    tags_list = []
    for tag_key in tag_keys:
        if type(tags[tag_key]) == list:
            tags_list.extend(tags[tag_key])
        else:
            tags_list.append(tags[tag_key])
    # tags_list = [tags[v] for v in tag_keys]
    eidx = np.where(np.isin(elem[:,-1],tags_list)==1)[0]
    vtx = np.unique(elem[eidx,0:4].flatten())

    return vtx, eidx

def check_binary_or_txt(elempath:str) -> bool:
    binary_exists = False
    text_exists = False
    elempath_no_ext = os.path.splitext(elempath)[0]
    
    bin_exts = ['belem', 'bpts'] 
    b_mesh_files_list = [f'{elempath_no_ext}.{ext}' for ext in bin_exts]

    bin_exts = ['elem', 'pts'] 
    mesh_files_list = [f'{elempath_no_ext}.{ext}' for ext in bin_exts]

    if all([os.path.exists(f) for f in b_mesh_files_list]):
        logger.info(f"Binary mesh files found: {b_mesh_files_list}")
        binary_exists = True

    elif all([os.path.exists(f) for f in mesh_files_list]):
        logger.info(f"Txt Mesh files found: {mesh_files_list}")
        text_exists = True

    else :
        raise FileNotFoundError(f"Could not find the mesh file: {elempath}")
    
    return binary_exists, text_exists

EXT_CHOICES = ['elem', 'belem']
def swap_between_binary_and_text(heartFolder:str, sims_folder:str, simulation_mesh:str, ext_needed:str) : 
    if ext_needed  not in EXT_CHOICES:
        error_msg = f"Extension not recognised. Accepted: {EXT_CHOICES}"
        logger.error(error_msg)
        raise Exception(error_msg)
    
    fourch = FourChamberModeler(heartFolder)
    fourch.set_sdir_type('sims', sims_folder)
    fourch.set_log_dir(fourch.SIMS('logs'))
    elempath = fourch.SIMS(f'{simulation_mesh}')

    return basic_swap_between_binary_and_text(elempath, ext_needed)

def basic_swap_between_binary_and_text(meshpath:str, ext_needed:str) -> str: 
    if ext_needed  not in EXT_CHOICES:
        error_msg = f"Extension not recognised. Accepted: {EXT_CHOICES}"
        logger.error(error_msg)
        raise Exception(error_msg)
    
    meshpath_no_ext = os.path.splitext(meshpath)[0]
    ifmt = '' 
    ofmt = ''
    if ext_needed == 'elem' :
        ifmt = 'carp_bin'
        ofmt = 'carp_txt'
    elif ext_needed == 'belem' :
        ifmt = 'carp_txt'
        ofmt = 'carp_bin'

    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.dirname(meshpath))
    mshtl.convert(meshpath_no_ext, meshpath_no_ext, ifmt=ifmt, ofmt=ofmt)

    return f'{meshpath_no_ext}.{ext_needed}', ext_needed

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

def check_for_binary_mesh(mesh_file:str) -> str: 
    bin_exts = ['belem', 'bpts', 'blon'] 
    mesh_files_list = [f'{mesh_file}.{ext}' for ext in bin_exts]
    if all([os.path.exists(f) for f in mesh_files_list]):
        logger.info(f"Binary mesh files found: {mesh_files_list}")
        return mesh_file
    
    mesh_path = os.path.dirname(mesh_file)
    mesh_name = os.path.basename(mesh_file)
    dst_name = mesh_name
    dst_file = os.path.join(mesh_path, dst_name)

    logger.info(f"Converting mesh to binary format: {dst_file}")
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(mesh_path, 'logs'))

    mshtl.convert(mesh_file, dst_file, 'carp_txt', 'carp_bin')   

    return dst_file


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
    
    fourch.carp_runner.w_ekbatch(fourch.SIMS(submission_dic['meshname']), ' '.join(init_sims_list), submission_dic['tags_activated'])
    
    output_sims_folder = os.path.join(scenario_path, 'simulations')
    fourch.bcmd.mymkdir(output_sims_folder) 
    for init_sim_pth in init_sims_list:
        init_sim_file = init_sim_pth.split('/')[-1]
        fourch.bcmd.mymv(f'{init_sim_pth}.dat', os.path.join(output_sims_folder, f'{init_sim_file}.dat'))


def electrophysiology_output(simulation_output_folder, elem_file, tags, sample_list, output_file='Y.txt'):
    
    def check_act(act, vtx, where_str):
        vtx_res = vtx.copy()
        problematic_vtx = np.where(act[vtx] >= MAX_AT)[0]

        if problematic_vtx.size > MAX_PROBLEMATIC_VTX: 
            msg = f"[WARNING] {problematic_vtx.size:,.0f} vertices in {where_str} have activation times > {MAX_AT}."
            logger.error(msg)
            raise Exception(msg)

        if problematic_vtx.size > 0:
            for i in problematic_vtx:
                vertex_index = vtx_res[i]
                logger.info(f"Vertex {vertex_index} in {where_str} has activation time > MAX_AT ({MAX_AT}).")
            
            vtx_res = np.setdiff1d(vtx_res, vtx_res[problematic_vtx])
            
        # Check if there are negative activation times in the region.
        if np.min(act[vtx_res]) < 0:
            raise Exception(f"The {where_str} contain a negative activation time.")
        
        return vtx_res

    logger.info('Reading mesh elem file...')
    elem = read_elem(elem_file, 'Tt', tags=True)
    # num_elems = elem.shape[0]

    LV_VTX, _ = get_vtx_eidx(elem, tags, ["LV"])
    RV_VTX, _ = get_vtx_eidx(elem, tags, ["RV"])
    FEC_VTX, _ = get_vtx_eidx(elem, tags, ["FEC_LV", "FEC_RV", "FEC_SV"])
    LA_VTX, _ = get_vtx_eidx(elem, tags, ["LA"])
    RA_VTX, _ = get_vtx_eidx(elem, tags, ["RA"])
    BB_VTX, _ = get_vtx_eidx(elem, tags, ["BB", "bachmann_bundle"])
     
    # V_EIDX = np.where(np.isin(elem[:,-1],tags["ventricles"]+tags["fast_endo"])==1)[0] # fast_endo is the same as FEC in the tags
    # A_EIDX = np.where(np.isin(elem[:,-1],tags["atria"]+tags["bachmann_bundle"])==1)[0] # bachmann_bundle is the same as BB in the tags

    V_VTX = LV_VTX.tolist() + RV_VTX.tolist() + FEC_VTX.tolist()
    A_VTX = LA_VTX.tolist() + RA_VTX.tolist() + BB_VTX.tolist()

    output = np.zeros((len(sample_list),6)) # 6 columns: LV, RV, V, LA, RA, A 

    list_of_vtx = [(LV_VTX, "LV"), (RV_VTX, "RV"), (V_VTX, "Ventricles"), (LA_VTX, "LA"), (RA_VTX, "RA"), (A_VTX, "Atria")]

    count = 0
    for dat_i in sample_list:
        dat_file = os.path.join(simulation_output_folder, dat_i)
        if not os.path.exists(dat_file):
            logger.info(f"[WARNING] File {dat_file} not found. Skipping...")
            continue

        logger.info(f'Computing output for {dat_i}...')
        act = np.loadtxt(dat_file, dtype=float)
        
        if np.count_nonzero(act > MAX_AT) > 0:
            logger.warning(f"[WARNING] {np.count_nonzero(act > MAX_AT):,.0f} elements have activation times greater than {MAX_AT:,.0f}. Capping them to {MAX_AT:,.0f}.")
            act[act > MAX_AT] = MAX_AT
            np.savetxt(dat_file.replace('.dat', '_mod.dat'), act, fmt="%g")

        for ix, (vtx, name) in enumerate(list_of_vtx):
            vtx = check_act(act, vtx, name)
            output[count, ix] = np.max(act[vtx]) - np.min(act[vtx])
            logger.info(f'Output for {dat_i}: {name}: {output[count,ix]}')

        count += 1

    np.savetxt(output_file,output,fmt="%g")
    output_file_explanation = output_file.replace('.txt', '_explanation.txt')
    with open(output_file_explanation, 'w') as f:
        f.write('LV RV V LA RA A\n')
        f.write('\tActivation time difference between max and min activation time in the region.\n')
        f.write('\tLV: Left Ventricle\n')
        f.write('\tRV: Right Ventricle\n')
        f.write('\tV: Ventricles (LV + RV + FEC)\n')
        f.write('\tLA: Left Atrium\n')
        f.write('\tRA: Right Atrium\n')
        f.write('\tA: Atria (LA + RA + BB)\n')