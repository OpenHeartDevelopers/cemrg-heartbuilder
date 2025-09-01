import argparse
import os
import json
import numpy as np
from functools import reduce

# from SIMULATION_library.electrode_utils import *
from cemrg_heartbuilder.modeling.file_utils import *

from cemrg_heartbuilder.common.ioutils import copy_file_no_header
from cemrg_heartbuilder.common.MeshtoolWrapper import MeshtoolWrapper
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def define_electrode_from_point(vtx_point,
								pts_mesh,
								vtx_output,
								radius):
	
	distance = np.linalg.norm(pts_mesh-pts_mesh[vtx_point,:],axis=1)
	electrode_idx = np.where(distance<=radius)[0]

	write_vtx(vtx_output,electrode_idx,init_row=2)

def float_to_tuple(f, n=0):
	mult = 10**n
	return tuple(mult*np.floor(x/mult) for x in f)  

def create_SAN(heartFolder):
	"""
	Function to extract the sinoatrial node vtx from the atrial fibres code.
	"""

	SAN_tags_pts_ra_endo = np.loadtxt(os.path.join(heartFolder,"atrial_fibres","UAC","RA_endo","MappedScalar_SAN.dat"),dtype=float)
	ra_endo_pts          = read_pts(os.path.join(heartFolder,"atrial_fibres","UAC","RA_endo","RA_only.pts"))
	fourch_pts           = read_pts(os.path.join(heartFolder,"pre_simulation","myocardium_AV_FEC_BB.pts"))

	finished = False
	N=0
	count = 0
	while not finished:
		fourch_dict = {float_to_tuple(elem, N): index for index, elem in enumerate(fourch_pts)}
		SAN_vtx_ra_endo = np.where(SAN_tags_pts_ra_endo > 0)

		SAN_pts = ra_endo_pts[SAN_vtx_ra_endo,:]
		SAN_vtx_fourch = np.array([fourch_dict.get(float_to_tuple(san_elem, N)) for san_elem in SAN_pts[0]])

		## get number of None values
		n_none = np.sum(SAN_vtx_fourch == None)
		if n_none == 0 or count > 3:
			finished = True
		else:
			logger.info('[Warning] Could not find SAN points. Increasing the number of decimals...')
			count+=1
			N+=1
		
		if count > 3:
			raise Exception("Could not find SAN points")

	output_filename = os.path.join(heartFolder,"pre_simulation","SAN.vtx")
	write_vtx(filename = output_filename, vtx = SAN_vtx_fourch)

	if os.path.exists(output_filename):
		logger.info(f'SAN vtx file created: {output_filename}')

def create_SAN_from_point(heartFolder, radius=2000.0):
	"""
	Function to extract the sinoatrial node vtx from the atrial fibres code.
	"""
	fourch_pts           = read_pts(os.path.join(heartFolder,"pre_simulation","myocardium_AV_FEC_BB.pts"))

	if not os.path.exists(os.path.join(heartFolder,"pre_simulation","SAN_point.vtx")):
		write_vtx(filename = os.path.join(heartFolder,"pre_simulation","SAN_point.vtx"), 
				   vtx = np.array([0],dtype=int))

		print("Select a point for the SAN stimulus behing the SVC")
		choice = input("Have you selected the point? [y/n]")
		while choice!='y':
			choice = input("Have you selected the point? [y/n]")

	SAN_vtx_point = read_vtx(os.path.join(heartFolder,"pre_simulation","SAN_point.vtx"))

	define_electrode_from_point(SAN_vtx_point,
								fourch_pts,
								os.path.join(heartFolder,"pre_simulation","SAN.vtx"),
								radius)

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
		if f not in ["SAN"]:
			logger.info(f)
			electrode_idx = find_electrode_UVC_cylinder(uvc = uvc, fascicles_settings = fascicles_settings[f])
			write_vtx(output_folder+"/"+f+".vtx", biv_nod[electrode_idx],init_row=2)

def find_closest_UVC_point(target_dct,
						   uvc):

	z0 = target_dct["z"]
	rho0 = target_dct["rho"]
	phi0 = target_dct["phi"]
	v0 = target_dct["v"]

	z = uvc[:,0]
	rho = uvc[:,1] 
	phi = uvc[:,2] 
	v = uvc[:,3] 

	surface_v = np.intersect1d(np.where(v==v0)[0],np.where(rho==rho0)[0])

	distance = 0.5*(np.abs(phi[surface_v]-phi0)+np.abs(z[surface_v]-z0))
	closest = surface_v[np.argmin(distance)]

	return closest

def find_electrode(closest,
				   pts,
				   uvc,
				   fascicles_settings):

	v0 = fascicles_settings["v"]
	rho0 = fascicles_settings["rho"]

	rho = uvc[:,1] 
	v = uvc[:,3] 

	surface_v = np.intersect1d(np.where(v==v0)[0],np.where(rho==rho0)[0])
	
	distance = np.linalg.norm(pts[surface_v,:]-pts[closest,:],axis=1)
	electrode_idx = surface_v[np.where(distance<=fascicles_settings["radius"])[0]]

	electrode_idx = np.unique(electrode_idx)

	return electrode_idx

def define_fascicles(bivpts_file,
					 bivnod_file,
					 bivuvc_file,
					 fascicles_settings,
					 output_folder,
					 header_uvc=1):

	biv_pts = read_pts(bivpts_file)

	biv_nod = read_nod_eidx(bivnod_file)

	uvc = np.loadtxt(bivuvc_file,dtype=float,skiprows=header_uvc)

	if uvc.shape[0]!=biv_nod.shape[0]:
		raise Exception(".nod file and UVCs do not match in size.")

	fascicles_list = list(fascicles_settings.keys())

	logger.info('Finding fascicles...')

	for f in fascicles_list: print(f)

	closest_idx = []
	for f in fascicles_list:

		if f not in ["SAN"]:

			closest = find_closest_UVC_point(fascicles_settings[f],uvc)
			electrode_idx = find_electrode(closest,biv_pts,uvc,fascicles_settings[f])	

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
	PRESIM = lambda x: os.path.join(args.heartFolder,"pre_simulation",x)
	# We need the combined UVCs without the first line

	bivuvc_file           = os.path.join(args.heartFolder,"surfaces_uvc","BiV","uvc","BiV.uvc")
	bivuvc_file_no_header = os.path.join(args.heartFolder,"surfaces_uvc","BiV","uvc","BiV_no_header.uvc")

	# cmd = "tail -n +2 " + bivuvc_file + " > " + bivuvc_file_no_header
	# os.system(cmd)
	copy_file_no_header(bivuvc_file,bivuvc_file_no_header, skip_lines=1)

	# We read the fascicle settings
	with open(args.fascicles_settings,"r") as f:
		fascicles_settings = json.load(f)

	# ### Ventricular electrodes

	# define_fascicles_UVC(bivnod_file    = os.path.join(args.heartFolder,"surfaces_uvc","BiV","BiV.nod"),
	# 				 bivuvc_file        = bivuvc_file_no_header,
	# 				 fascicles_settings = fascicles_settings,
	# 				 output_folder      = PRESIM(''))

	define_fascicles(bivpts_file    = os.path.join(args.heartFolder,"surfaces_uvc","BiV","BiV.pts"),
					 bivnod_file    = os.path.join(args.heartFolder,"surfaces_uvc","BiV","BiV.nod"),
					 bivuvc_file        = bivuvc_file_no_header,
					 fascicles_settings = fascicles_settings,
					 output_folder      = PRESIM(''),
					 header_uvc=0)
	
	vtx_file_list_lv = [PRESIM(electrode) for electrode in ["LVsept.vtx","LVpost.vtx","LVant.vtx"]]
	vtx_file_list_rv = [PRESIM(electrode) for electrode in ["RVsept.vtx","RVmod.vtx"]]

	combine_electrode(vtx_file_list = vtx_file_list_lv, vtx_file_out  = PRESIM("fascicles_lv.vtx"))
	combine_electrode(vtx_file_list = vtx_file_list_rv, vtx_file_out  = PRESIM("fascicles_rv.vtx"))
	
	# Atrial electrodes
	if args.auto_san:
		create_SAN(heartFolder = args.heartFolder)
	else:
		create_SAN_from_point(heartFolder = args.heartFolder,
							  radius = fascicles_settings["SAN"]["radius"])

	# For quality check
	vtx2pts(vtx_file = PRESIM("fascicles_lv.vtx"),
			pts_file = PRESIM("myocardium_AV_FEC_BB.pts"))
	vtx2pts(vtx_file = PRESIM("fascicles_rv.vtx"),
			pts_file = PRESIM("myocardium_AV_FEC_BB.pts"))
	vtx2pts(vtx_file = PRESIM("SAN.vtx"),
			pts_file = PRESIM("myocardium_AV_FEC_BB.pts"))
					  
					 
if __name__ == '__main__':

	parser = argparse.ArgumentParser()
	parser.formatter_class = argparse.ArgumentDefaultsHelpFormatter

	parser.add_argument('--heartFolder', type=str, default=None,
						help='Provide path to the heart folder')
	parser.add_argument('--fascicles_settings', type=str, default=None,
						help='Provide path to the fascicle settings file')
	parser.add_argument('--auto-san', action='store_true',
						help='If set, will automatically create the SAN electrode from a point and a radius')
	
	args = parser.parse_args()

	main(args)