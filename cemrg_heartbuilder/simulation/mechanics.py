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
from cemrg_heartbuilder.common.config import configure_logging

logger = configure_logging(log_name=__name__) 

def file_exists(full_file_path):
    if not os.path.isfile(full_file_path):
        raise Exception("You need to have the file " + full_file_path)
    
def extract_simulation_strain(carpwrap: CarpWrapper, igb_file, first_frame, last_frame, output_file) : 
    if not os.path.isfile(igb_file):
        raise Exception(f"File {igb_file} does not exist.")
    
    if not os.path.isfile(output_file):
        carpwrap.w_igbextract(igb_file, output_file, ofmt='ascii_1pLn', first_frame=first_frame, last_frame=last_frame)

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
      
    LV_EIDX = np.where(np.isin(elem[:,-1],tags["lv"]+tags["fast_endo_lv"])==1)[0]
    RV_EIDX = np.where(np.isin(elem[:,-1],tags["rv"]+tags["fast_endo_rv"])==1)[0]
    LA_EIDX = np.where(np.isin(elem[:,-1],tags["la"])==1)[0]
    RA_EIDX = np.where(np.isin(elem[:,-1],tags["ra"])==1)[0]

    V_EIDX = np.where(np.isin(elem[:,-1],tags["lv"]+tags['rv']+tags["fast_endo"])==1)[0]
    A_EIDX = np.where(np.isin(elem[:,-1],tags["atria"]+tags["bachmann_bundle"])==1)[0]

    LV_VTX = np.unique(elem[LV_EIDX,0:4].flatten())
    RV_VTX = np.unique(elem[RV_EIDX,0:4].flatten())
    LA_VTX = np.unique(elem[LA_EIDX,0:4].flatten())
    RA_VTX = np.unique(elem[RA_EIDX,0:4].flatten())

    V_VTX = np.unique(elem[V_EIDX,0:4].flatten())
    A_VTX = np.unique(elem[A_EIDX,0:4].flatten())

    chambers = ['lv','rv','la','ra']

    Y = np.zeros((last_sample-start_sample+1,len(chambers)+6),dtype=float)
    mask_output = np.zeros((last_sample-start_sample+1,),dtype=float)

    carp_wrapper = CarpWrapper()
    carp_wrapper.set_log_dir(output_folder)

    for i in range(start_sample,last_sample+1):
        base_i=f'{basename}{i}'
        base_folder=os.path.join(output_folder,base_i)
        
        for j,c in enumerate(chambers):
            ch_endo_vol = os.path.join(base_folder, f'{c}_endo.vol.dat')
            if not os.path.isfile(ch_endo_vol) : 
                print(f"Simulation #{base_i} failed, {ch_endo_vol} does not exist")
                continue

            volume = np.loadtxt(ch_endo_vol,dtype=float,usecols=[1])
            if volume.shape[0]==tend+1:
                mask_output[i] = 1
                Y[i,j] = np.max(volume)
            else: 
                msg=f"Simulation #{base_i} failed, volume file has length {volume.shape[0]} while it should be {tend+1}"
                logger.error(msg)
                    
        if mask_output[i] != 1:
            print(f"Simulation #{base_i} failed, skipping...")
            continue

        extract_simulation_strain(carp_wrapper, f"{base_folder}/fiberProjectedStrain.igb", first_frame, last_frame, f"{base_folder}/fiberProjectedStrain.txt")
        # if not os.path.isfile(f"{base_folder}/fiberProjectedStrain.txt"):
        #     print(f"Extracting strains for simulation #{i}, assuming the last frame in {last_frame}")
        #     carp_wrapper.w_igbextract()
        #     os.system(f"igbextract -o ascii_1pLn --f0={last_frame} --f1={last_frame} -O {output_folder}/{basename}{i}/fiberProjectedStrain.txt {output_folder}/{basename}{i}/fiberProjectedStrain.igb")
        
        # load strains
        logger.info(f'Computing mean strains {base_i}...')
        strains = np.loadtxt(os.path.join(base_folder, 'fiberProjectedStrain.txt'),dtype=float,skiprows=1)  

        # strains per chamber
        Y[i,j+1] = np.mean(strains[LV_VTX])  
        Y[i,j+2] = np.mean(strains[RV_VTX])  
        Y[i,j+3] = np.mean(strains[LA_VTX])  
        Y[i,j+4] = np.mean(strains[RA_VTX])  
        # ventricular strains
        strains_v = np.mean(strains[V_VTX])
        Y[i,j+5] = strains_v    
        # atrial strains
        strains_a = np.mean(strains[A_VTX])
        Y[i,j+6] = strains_a
    
    np.savetxt(output_file,Y,fmt="%g")
    np.savetxt(mask_output_file,mask_output,fmt="%d")

def plot_passive_output_avoid_crashes(output_folder,
						start_sample=0,
						last_sample=0,
						basename="",
						figname=None,
                        mask_output_file="output_mask.txt"):
     
    mask = np.loadtxt(mask_output_file,dtype=int)

    chambers = ['lv','rv','la','ra']
	
    ax = plt.figure(figsize=(10,10), constrained_layout=True).subplots(2, 2)
    ax = ax.flatten()
    for i in range(start_sample,last_sample+1):
        if mask[i]:
            for j,c in enumerate(chambers):
                volume = np.loadtxt(output_folder+'/'+basename+str(i)+'/'+c+'_endo.vol.dat',dtype=float,usecols=[1])
                pressure = np.loadtxt(output_folder+'/'+basename+str(i)+'/'+c+'_endo.nbc_p.dat',dtype=float,usecols=[1])*kPa_to_mmHg
                
                ax[j].plot(volume,pressure,color='#3489eb')
                ax[j].set_xlabel(c+' volume [mL]')
                ax[j].set_ylabel(c+' pressure [mmHg]')

    if figname is not None:
        plt.savefig(figname,dpi=300)
    else:
        plt.show()