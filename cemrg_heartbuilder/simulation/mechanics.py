import argparse
import os
import numpy as np
import matplotlib.pyplot as plt

from cemrg_heartbuilder.common.json_utils import load_json, set_default_json_if_not_found
from cemrg_heartbuilder.common.ioutils import BasicCommands
from cemrg_heartbuilder.meshing.ModelCreationParameters import DEFAULT_EP_VELOCITIES, DEFAULT_EP_TAGS
from cemrg_heartbuilder.modeling.FourChamberModeler import FourChamberModeler
from cemrg_heartbuilder.modeling.carp_wrapper import CarpWrapper 
from cemrg_heartbuilder.modeling.file_utils import read_tets 
from cemrg_heartbuilder.simulation.toolbox import get_vtx_eidx
from cemrg_heartbuilder.common.config import configure_logging

logger = configure_logging(log_name=__name__) 
CHAMBERS = ['lv','rv','la','ra']
kPa_to_mmHg = 7.50062
mmHg_to_kPa = 1./kPa_to_mmHg
def file_exists(full_file_path):
    if not os.path.isfile(full_file_path):
        raise Exception("You need to have the file " + full_file_path)
    
def extract_simulation_strain(carpwrap: CarpWrapper, igb_file, first_frame, last_frame, output_file) : 
    if not os.path.isfile(igb_file):
        raise Exception(f"File {igb_file} does not exist.")
    
    if not os.path.isfile(output_file):
        carpwrap.w_igbextract(igb_file, output_file, ofmt='ascii_1pLn', first_frame=first_frame, last_frame=last_frame)

def extract_max_volume(output_folder, basename, time_end) : 
    chambers = CHAMBERS 
    base_folder = os.path.join(output_folder, basename)
    Y_output = np.zeros((1, len(chambers) + 6), dtype=float)
    volume_sizes = np.zeros((len(chambers),), dtype=float)
    mask_volume = 0 # assumes something went wrong with simulation
    for j,c in enumerate(chambers):
        ch_endo_vol = os.path.join(base_folder, f'{c}_endo.vol.dat')
        if not os.path.isfile(ch_endo_vol) : 
            print(f"Simulation [{basename}] failed, {ch_endo_vol} does not exist")
            continue

        volume = np.loadtxt(ch_endo_vol,dtype=float,usecols=[1])

        if volume.shape[0] == time_end+1:
            volume_sizes[j] = volume.shape[0]
            Y_output[j] = np.max(volume)
            mask_output = 1
    
    Y_dict = {
        'Y': Y_output, 
        'volume_sizes': volume_sizes, 
        'mask_output' : mask_output
    }

    return Y_dict

def extract_strains(carpwrap: CarpWrapper, igb_folder:str, first_frame: int, last_frame:int = None, igb_basename:str = "fiberProjectedStrain"):
    path_no_ext = os.path.join(igb_folder, igb_basename)
    last_frame = first_frame if last_frame is None else last_frame

    extract_simulation_strain(carpwrap, f"{path_no_ext}.igb", first_frame, last_frame, f"{path_no_ext}.txt")
    
    strains = np.loadtxt(f"{path_no_ext}.txt",dtype=float,skiprows=1)

    return strains

def passive_output_per_chamber(output_folder,
				   elem_file,
				   tags,
				   start_sample=0,
				   last_sample=0,
				   basename="",
				   tend=50,
				   output_file="Y.txt",
				   mask_output_file="output_mask.txt",
                   last_frame=5):

    elem = read_tets(elem_file)
    
    LV_VTX, _ = get_vtx_eidx(elem, tags, ["LV", "FEC_LV"])
    RV_VTX, _ = get_vtx_eidx(elem, tags, ["RV", "FEC_RV"])
    LA_VTX, _ = get_vtx_eidx(elem, tags, ["LA"])
    RA_VTX, _ = get_vtx_eidx(elem, tags, ["RA"])

    V_VTX = LV_VTX + RV_VTX
    A_VTX,  _ = get_vtx_eidx(elem, tags, ["LA", "RA", "BB"])
    # V_VTX,  _ = get_vtx_eidx(elem, tags, ["lv", "rv", "fast_endo"])

    chambers = CHAMBERS

    Y = np.zeros((last_sample-start_sample+1,len(chambers)+6),dtype=float)
    mask_output = np.zeros((last_sample-start_sample+1,),dtype=float)

    carp_wrapper = CarpWrapper()
    carp_wrapper.set_log_dir(output_folder)

    for i in range(start_sample,last_sample+1):
        base_i=f'{basename}{i}'
        base_folder=os.path.join(output_folder,base_i)

        y_output_dict = extract_max_volume(output_folder=base_folder, basename=base_i, time_end=tend)
        mask_output[i] = y_output_dict['max_output']
        for jx, vol in enumerate(y_output_dict['Y']) : 
            last_index = jx 
            Y[i, jx] = vol
                    
        if mask_output[i] != 1:
            print(f"Simulation #{base_i} failed, skipping...")
            continue

        strains = extract_strains(carp_wrapper, base_folder, first_frame=last_frame, last_frame=last_frame)

        # strains per chamber and ventricular/atrial strains
        strain_indices = [LV_VTX, RV_VTX, LA_VTX, RA_VTX, V_VTX, A_VTX]
        Y[i, last_index+1:last_index+6] = [np.mean(strains[idx]) for idx in strain_indices]
    
    np.savetxt(output_file,Y,fmt="%g")
    np.savetxt(mask_output_file,mask_output,fmt="%d")

def plot_passive_output_avoid_crashes(output_folder,
						start_sample=0,
						last_sample=0,
						basename="",
						figname=None,
                        mask_output_file="output_mask.txt"):
     
    mask = np.loadtxt(mask_output_file,dtype=int)

    chambers = CHAMBERS
	
    ax = plt.figure(figsize=(10,10), constrained_layout=True).subplots(2, 2)
    ax = ax.flatten()
    for i in range(start_sample,last_sample+1):
        base_i=f'{basename}{i}'
        base_folder=os.path.join(output_folder,base_i)
        if mask[i]:
            for j,c in enumerate(chambers):
                ch_endo_vol = os.path.join(base_folder, f'{c}_endo')
                volume = np.loadtxt(os.path.join(base_folder, f'{ch_endo_vol}.vol.dat'),dtype=float,usecols=[1])
                pressure = np.loadtxt(os.path.join(base_folder, f'{ch_endo_vol}nbc_p.dat'),dtype=float,usecols=[1])*kPa_to_mmHg 
                
                ax[j].plot(volume,pressure,color='#3489eb')
                ax[j].set_xlabel(c+' volume [mL]')
                ax[j].set_ylabel(c+' pressure [mmHg]')

    if figname is not None:
        plt.savefig(figname,dpi=300)
    else:
        plt.show()