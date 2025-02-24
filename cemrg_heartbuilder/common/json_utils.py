import json
import numpy

from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, numpy.integer):
            return int(obj)
        elif isinstance(obj, numpy.floating):
            return float(obj)
        elif isinstance(obj, numpy.ndarray):
            return obj.tolist()
        return json.JSONEncoder.default(self, obj)

def save_json(dct, filename):
    logger.info(f"Saving {filename} file...")
    filename += ".json" if not filename.endswith(".json") else ""
    with open(filename, "w") as f:
        json.dump(dct, f, cls=NumpyEncoder, indent=4)
    return

def numpy_hook(dct):
    for key, value in dct.items():
        if isinstance(value, list):
            value = numpy.array(value)
            dct[key] = value
    return dct

def load_json(filename):
    logger.info(f"Reading {filename} file...")
    filename += ".json" if not filename.endswith(".json") else ""
    dct = {}
    with open(filename, "r") as f:
        dct = json.load(f, object_hook=numpy_hook)
    return dct

def json_to_init(stimuli:str, tag_file:str, json_param_file:str, init_filename:str) : 
    
    tags = load_json(tag_file) # Read tags
    params = load_json(json_param_file) # Read CVs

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
        temp = numpy.loadtxt(vtxFile, dtype=int, skiprows=2, ndmin=1)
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
                f.write('%d %f\n' % (vtx[i],0))
            else:
                for n in vtx[i]:
                    f.write('%d %f\n' % (int(n),0))

        return_tags_str = ''
        # ek regions
        for i,tag_name in enumerate(tags_ventricles_names):
            f.write('%d %f %f %f\n' % (int(tags[tag_name]), 
                                       float(params["EP"][CV_ventricle_name]), 
                                       float(params["EP"][CV_ventricle_name])*float(params["EP"][k_ventricles_name]), 
                                       float(params["EP"][CV_ventricle_name])*float(params["EP"][k_ventricles_name])))
            return_tags_str += ',' + str(int(tags[tag_name]))

        for i,tag_name in enumerate(tags_FEC_names):
            f.write('%d %f %f %f\n' % (int(tags[tag_name]), 
                                       float(params["EP"][CV_ventricle_name])*float(params["EP"][k_FEC_name]), 
                                       float(params["EP"][CV_ventricle_name])*float(params["EP"][k_FEC_name]), 
                                       float(params["EP"][CV_ventricle_name])*float(params["EP"][k_FEC_name])))
            return_tags_str += ',' + str(int(tags[tag_name]))

        for i,tag_name in enumerate(tags_atria_names):
            f.write('%d %f %f %f\n' % (int(tags[tag_name]), 
                                       float(params["EP"][CV_atria_name]), 
                                       float(params["EP"][CV_atria_name])*float(params["EP"][k_atria_name]), 
                                       float(params["EP"][CV_atria_name])*float(params["EP"][k_atria_name])))
            return_tags_str += ',' + str(int(tags[tag_name]))

        for i,tag_name in enumerate(tags_bachmann_names):
            f.write('%d %f %f %f\n' % (int(tags[tag_name]), 
                                       float(params["EP"][CV_atria_name])*float(params["EP"][k_BB_name]), 
                                       float(params["EP"][CV_atria_name])*float(params["EP"][k_BB_name]), 
                                       float(params["EP"][CV_atria_name])*float(params["EP"][k_BB_name])))
            return_tags_str += ',' + str(int(tags[tag_name]))
    
    return return_tags_str[1:]




