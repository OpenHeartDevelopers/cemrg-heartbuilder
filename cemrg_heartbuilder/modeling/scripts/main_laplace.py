import os
import sys

from cemrg_heartbuilder.modeling.file_utils import *
from cemrg_heartbuilder.common.CommandRunner import CommandRunner
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

import argparse
import warnings

def main(args):

	warnings.warn("The following executables should be in your PATH: carp.pt, igbextract, GlVTKConvert.")
    
	meshname = args.meshname
	endo = args.endo	
	epi = args.epi
      
	runner = CommandRunner()
	runner.set_log_dir(os.path.join(args.outdir, 'logs'))
	logger.info('Running endo-epi Laplace on '+args.meshname+'...')

	logger.info('Converting surfaces to vtx files...')
	endo_surf = read_elem(endo,el_type='Tr',tags=False, check_format=False)
	endo_vtx = surf2vtx(endo_surf)
	write_vtx(endo+".vtx",endo_vtx,init_row=2)	

	# pts = np.loadtxt(meshname+".pts",skiprows=1)
	# pts_endo = pts[endo_vtx]
	# np.savetxt(endo+".pts",pts_endo,fmt="%g",delimiter=" ")

	epi_surf = read_elem(epi,el_type='Tr',tags=False, check_format=False)
	epi_vtx = surf2vtx(epi_surf)
	write_vtx(epi+".vtx",epi_vtx,init_row=2)	

	# pts_epi = pts[epi_vtx]
	# np.savetxt(epi+".pts",pts_epi,fmt="%g",delimiter=" ")

	logger.info('Running Laplace solution endo to epi...')

	cmd = "carp.pt +F "+args.parfile+" -simID "+args.outdir+" -meshname "+meshname+" -stimulus[0].vtx_file "+endo+" -stimulus[1].vtx_file "+epi
	runner.run_command(cmd)	

	logger.info('Converting igb to .dat file...')

	cmd = "igbextract "+args.outdir+"/phie.igb -o ascii -f 0 -F 0 -O "+args.outdir+"/phie.dat"
	runner.run_command(cmd)	

	logger.info('Converting to VTK to visualize...')

	cmd = "GlVTKConvert -m "+meshname+" -n "+args.outdir+"/phie.dat -o "+args.outdir+"/laplace_endo_epi --trim-names" 
	runner.run_command(cmd)


if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.formatter_class = argparse.ArgumentDefaultsHelpFormatter

    parser.add_argument('--meshname', type=str, default=None,
                        help='Provide path to the carp mesh')

    parser.add_argument('--endo', type=str, default=None,
                        help='Provide path to the surf file for the endocardium')

    parser.add_argument('--epi', type=str, default=None,
                        help='Provide path to the surf file for the epicardium')

    parser.add_argument('--parfile', type=str, default="./parfiles/carpf_laplace_endo_epi.par",
                        help='Provide the par file for the Laplace solution')

    parser.add_argument('--outdir', type=str, default=None,
                        help='Provide the output directory for the Laplace solution')
    
    parser.add_argument('--heartFolder', type=str, default='', help='If set, will use default input names')

    args = parser.parse_args()

    main(args)