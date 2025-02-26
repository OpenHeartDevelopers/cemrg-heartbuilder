import numpy as np
from cemrg_heartbuilder.common.json_utils import load_json
from cemrg_heartbuilder.meshing.ModelCreationParameters import DEFAULT_EP_VELOCITIES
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




