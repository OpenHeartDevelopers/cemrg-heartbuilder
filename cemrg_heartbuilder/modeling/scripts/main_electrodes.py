import argparse
import numpy as np
from functools import reduce

# from SIMULATION_library.electrode_utils import *
from cemrg_heartbuilder.modeling.file_utils import *

from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def float_to_tuple(f, n=0):
	mult = 10**n
	return tuple(mult*np.floor(x/mult) for x in f)  


def find_electrode_UVC_cylinder(uvc, fascicles_settings):

	v0 = fascicles_settings["v"]
	rho0 = fascicles_settings["rho"]
	radius_rho = fascicles_settings["radius_rho"]

	rho = uvc[:,1] 
	v = uvc[:,3] 

	surface_v = reduce(np.intersect1d,
		    			(np.where(v==v0)[0],
       					 np.where(rho<=rho0)[0],
						 np.where(rho>=rho0-radius_rho)[0]
						 )
					   )
	
	distance = np.linalg.norm(uvc[surface_v,:][:,[0,2]]-np.array([fascicles_settings["z"],fascicles_settings["phi"]]),axis=1)
	
	electrode_idx = surface_v[np.where(distance<=fascicles_settings["radius_phi"])[0]]

	electrode_idx = np.unique(electrode_idx)

	return electrode_idx

def define_fascicles_UVC(bivnod_file,
							  bivuvc_file,
							  fascicles_settings,
							  output_folder):


	biv_nod = read_nod_eidx(bivnod_file)

	uvc = np.loadtxt(bivuvc_file,dtype=float)
	z = uvc[:,0]

	if z.shape[0]!=biv_nod.shape[0]:
		raise Exception(".nod file and UVCs do not match in size.")

	fascicles_list = list(fascicles_settings.keys())

	logger.info('Finding fascicles...')

	for f in fascicles_list:
		logger.info(f)
		electrode_idx = find_electrode_UVC_cylinder(uvc = uvc, fascicles_settings = fascicles_settings[f])
		write_vtx(output_folder+"/"+f+".vtx", biv_nod[electrode_idx],init_row=2)

def combine_electrode(vtx_file_list, vtx_file_out):
	
	vtx_out = []
	for v in vtx_file_list:
		vtx_tmp = read_vtx(v)
		vtx_tmp = np.atleast_1d(vtx_tmp)

		vtx_out += list(vtx_tmp)

	vtx_out = np.array(vtx_out)
	vtx_out = np.unique(vtx_out)

	write_vtx(vtx_file_out,vtx_out,init_row=2)

def write_pts(pts,filename):

	logger.info(f'Writing {filename}...')
	
	# Ensure pts is a 2D array with shape (N, 3)
	pts = np.atleast_2d(pts)

	assert pts.shape[1] == 3
	with open(filename, 'w') as fp:
		fp.write('{}\n'.format(pts.shape[0]))
		for pnt in pts:
			fp.write('{0[0]} {0[1]} {0[2]}\n'.format(pnt))
	fp.close()

def vtx2pts(vtx_file, pts_file):

	vtx = read_vtx(vtx_file)
	pts = read_pts(pts_file)

	pts_vtx = pts[vtx,:]

	write_pts(pts_vtx,vtx_file+".pts")

def main(args):
	from cemrg_heartbuilder.modeling.FourChamberModeler import FourChamberModeler
	modeler = FourChamberModeler(
		heart_folder=args.heartFolder,
		fully_automatic=not args.manual_san,
	)
	modeler.main_electrodes_process(args.fascicles_settings)


if __name__ == '__main__':

	parser = argparse.ArgumentParser()
	parser.formatter_class = argparse.ArgumentDefaultsHelpFormatter

	parser.add_argument('--heartFolder', type=str, default=None,
						help='Provide path to the heart folder')
	parser.add_argument('--fascicles_settings', type=str, default=None,
						help='Provide path to the fascicle settings file')
	parser.add_argument('--manual-san', '--manual', action='store_true',
						help='If set, pause and prompt the user to select the SAN seed point manually')

	args = parser.parse_args()

	main(args)