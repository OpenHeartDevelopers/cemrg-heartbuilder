import os
import sys

import argparse
import warnings

from cemrg_heartbuilder.common.json_utils import *
from cemrg_heartbuilder.modeling.mesh_utils import *
from cemrg_heartbuilder.modeling.meshtools_utils import *
from cemrg_heartbuilder.modeling.file_utils import setup_sim
from cemrg_heartbuilder.modeling.simulation_utils import motion_atria_BC

from cemrg_heartbuilder.common.ioutils import BasicCommands
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name='[SCRIPT][MAIN_SURFS_PRESIM]')

def main(args):

	warnings.warn("MAKE SURE INPUT TAGS ARE CORRECT")

	input_tags = load_json(args.input_tags_setup)
	try : 
		print(f"input_tags[FEC]: {input_tags['FEC']}")
	except KeyError:
		input_tags['FEC'] = input_tags['FEC_LV']
		print(f"input_tags[FEC_LV]: {input_tags['FEC_LV']}")

	heartFolder = args.heartFolder
	bivFolder = args.bivFolder
	laFolder = args.laFolder
	raFolder = args.raFolder
	mesh = args.meshPath
	map_settings = args.map_settings 
	electrodes_names = args.electrodes_names

	presimFolder = args.heartFolder+"/pre_simulation/"
	meshName = "myocardium_AV_FEC_BB"
	mesh = presimFolder+meshName
      
	bcmd = BasicCommands()
        
	electrodes_paths_array = [os.path.join(presimFolder, el) for el in electrodes_names.split(",")]

	logger.info('Extracting the surface for the perciardium boundary condition')
	meshtool_extract_peri(mesh,presimFolder,input_tags)

	surf2vtk(mesh,presimFolder+"/epicardium_for_sim"+".surf",presimFolder+"/epicardium_for_sim"+".vtk")
	bcmd.myrm(f'{presimFolder}/*CC*')

	logger.info('Extracting the epi and LV/RV/LA/RA endo surfaces')
	bcmd.mymkdir(os.path.join(presimFolder,"surfaces_simulation"))
	meshtool_extract_epi_endo_surfs(mesh,presimFolder,input_tags)

	bcmd.myrm(f'{presimFolder}/surfaces_simulation/surface_heart_CC.*')

	logger.info('Extracting the surfaces of the rings')
	bcmd.mymkdir(os.path.join(presimFolder,"surfaces_simulation/surfaces_rings"))
	meshtool_extract_rings(mesh,presimFolder,input_tags)

	logger.info("Setting up the pericardium scale...")
	set_pericardium(mesh,presimFolder,heartFolder)


	logger.info("Setting up the pericardium for the atria...")
	la_mesh=os.path.join(heartFolder,"surfaces_uvc_LA/la")
	motion_atria_BC(la_mesh,os.path.join(la_mesh, 'uvc'),"la",map_settings)

	ra_mesh=os.path.join(heartFolder,"surfaces_uvc_RA/ra")
	motion_atria_BC(ra_mesh,os.path.join(ra_mesh, 'uvc'),"ra",map_settings)

	logger.info("Combining the pericardium scaling maps for the ventricles and the atria...")
	combine_elem_dats(heartFolder,presimFolder)

	logger.info("Setting up a folder with the simulation-ready mesh")
	setup_sim(heartFolder,presimFolder,electrodes_paths_array)


if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.formatter_class = argparse.ArgumentDefaultsHelpFormatter

    parser.add_argument('--heartFolder', type=str, default=None,
                        help='Provide path to the heart folder')

    parser.add_argument('--meshPath', type=str, default=None,
                        help='Provide path to mesh with atrial fibres (if applicable)')

    parser.add_argument('--bivFolder', type=str, default=None,
                        help='Provide path to folder containing BiV mesh (and uvc folder)')

    parser.add_argument('--laFolder', type=str, default=None,
                        help='Provide path to folder containing LA mesh (and uvc folder)')

    parser.add_argument('--raFolder', type=str, default=None,
                        help='Provide path to folder containing RA mesh (and uvc folder)')

    parser.add_argument('--input_tags_setup', type=str, default="./parfiles/input_tags_setup.json",
                        help='Provide json file with input tags settings')

    parser.add_argument('--map_settings', type=str, default="./parfiles/atria_map_settings.json",
                        help='Provide json file with settings for the atrial pericardium map')
    
    parser.add_argument('--electrodes_names', type=str, default=None,
		     			help='Provide comma-separated string of the name of the electrodes. They should be in the pre_simulation folder.')

    args = parser.parse_args()

    main(args)