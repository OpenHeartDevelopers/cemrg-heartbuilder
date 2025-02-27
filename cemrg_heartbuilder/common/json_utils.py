import os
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

def load_json(filename, default_dict={}):
    logger.info(f"Reading {filename} file...")
    filename += ".json" if not filename.endswith(".json") else ""

    set_default_json_if_not_found(filename, default_dict) 

    dct = {}
    with open(filename, "r") as f:
        dct = json.load(f, object_hook=numpy_hook)
    return dct

def set_default_json_if_not_found(filename, default_dict={}):
    filename += ".json" if not filename.endswith(".json") else ""
    if not os.path.exists(filename) and default_dict : 
        logger.warning(f"File {filename} not found. Saving and returning default dictionary.")
        save_json(default_dict, filename)
    elif os.path.exists(filename):
        logger.info(f"File {filename} found.")
    elif not default_dict:
        logger.warning(f"File {filename} not found and no default dictionary provided.")




