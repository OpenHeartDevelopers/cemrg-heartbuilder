import os
import sys
import argparse
import warnings

from cemrg_heartbuilder.modeling.file_utils import *
from cemrg_heartbuilder.modeling.mesh_utils import *
from cemrg_heartbuilder.modeling.linalg_utils import *

from cemrg_heartbuilder.common.ioutils import BasicCommands
from cemrg_heartbuilder.common.MeshtoolWrapper import MeshtoolWrapper
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def main(args):

	meshname_3d = args.meshname
	meshname_2d = args.meshname_uac

	logger.info('Mapping fibres from 2D to 3D on '+meshname_3d+'...')

	warnings.warn("The following executables should be in your PATH: meshtool.")

	logger.info('Mapping endo-epi Laplace solution from nodes to elements...')

	laplace_endo2elem(meshname_3d,
					  args.endo_epi_laplace)

	logger.info('Computing element centers on both meshes 3D and 2D meshes...')

	compute_elemCenters(meshname_3d,el_type="Tt")
	compute_elemCenters(meshname_2d,el_type="Tr")

	logger.info('Mapping fibres...')

	map_fibres_3d(args.endo_epi_laplace[:-4]+"_el.dat",
				  meshname_3d+"_elemCenters.pts",
				  meshname_2d+"_elemCenters.pts",
				  args.endo_fibres,
				  args.epi_fibres,
				  args.outmeshname+".lon",
				  map_tr_tt_file=meshname_3d+"_endo_to_3d.map")

	logger.info('Finding sheet direction...')

	find_transmural_direction(meshname_3d,
							  meshname_2d,
							  meshname_3d+"_elemCenters.pts",
				  			  meshname_2d+"_elemCenters.pts",
							  meshname_3d+"_transmural.lon")

	find_rotation_axes(args.outmeshname+".lon",
					   meshname_3d+"_transmural.lon",
					   meshname_3d+"_rotation_axes.lon")

	make_sheet_orthogonal(args.outmeshname+".lon",
						  meshname_3d+"_transmural.lon",
						  meshname_3d+"_rotation_axes.lon",
						  args.outmeshname+"_sheet.lon")

	logger.info('Converting to VTK for visualization...')
      
	bcmd = BasicCommands()
	bcmd.mycp(f'{meshname_3d}.elem', f'{args.outmeshname}_sheet.elem')
	bcmd.mycp(f'{meshname_3d}.pts', f'{args.outmeshname}_sheet.pts')
      
	mshtl = MeshtoolWrapper()
	mshtl.set_log_dir(os.path.join(os.path.dirname(args.outmeshname), 'logs'))
	mshtl.convert(f'{args.outmeshname}_sheet', f'{args.outmeshname}_sheet', '', 'vtk')
      

	### Now we correct the fibre orientation for the atrium
	#----------------------------------------------------------------------------------

	logger.info("## Correcting fibre orientation ##")
	correct_fibres(args.outmeshname)

	logger.info("## Substituted with new fibres ##")
	bcmd.mycp(args.outmeshname + "_corrected.lon", args.outmeshname + ".lon")

	logger.info("## Converting for visualisation with Paraview ##")
	mshtl.convert(args.outmeshname, args.outmeshname + "_fibres_corrected", '', 'vtk')

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.formatter_class = argparse.ArgumentDefaultsHelpFormatter

    parser.add_argument('--meshname', type=str, default=None,
                        help='Provide path to the carp mesh')

    parser.add_argument('--meshname_uac', type=str, default=None,
                        help='Provide path to the carp mesh with the fibres you want to map')

    parser.add_argument('--endo_fibres', type=str, default=None,
                        help='Provide path to the lon file with the endo fibres')

    parser.add_argument('--epi_fibres', type=str, default=None,
                        help='Provide path to the lon file with the epi fibres')

    parser.add_argument('--endo_epi_laplace', type=str, default=None,
                        help='Provide dat file with the endo-epi Laplace solution (defined on nodes)')

    parser.add_argument('--outmeshname', type=str, default=None,
                        help='Provide path to the output carp mesh')

    args = parser.parse_args()

    main(args)