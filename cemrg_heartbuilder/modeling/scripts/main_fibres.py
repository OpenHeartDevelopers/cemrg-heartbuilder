import argparse
import warnings
import os

import sys
import subprocess

# from cemrg_heartbuilder.modeling.mesh_utils import correct_fibres
from cemrg_heartbuilder.modeling.FourChamberModeler import FourChamberModeler
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)


def run_command_with_capture(command, show_output=False):
    result = subprocess.run(command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if show_output:
        print(result.stdout)
        print(result.stderr, file=sys.stderr)  # Print error to stderr
    return result

def main(args):

	# os.system("clear")

	heartFolder = args.heartFolder
	mshPath = args.mshPath
	fchPath = args.fchPath
	fchName = args.fchName
	alpha_endo = args.alpha_endo
	alpha_epi = args.alpha_epi
	beta_endo = args.beta_endo
	beta_epi = args.beta_epi
     
	fch_runner = FourChamberModeler(heart_folder=heartFolder)
	fch_runner.set_log_dir(os.path.join(heartFolder, 'logs'))
	fch_runner.set_fibres_angles(alpha_endo, alpha_epi, beta_endo, beta_epi)
	fibres_angles = fch_runner.get_fibres_angles_dict()
	fch_runner.set_sdir_type('mesh', args.msh_path_in)

	print(args.msh_path_in)
      
	fch_runner.main_fibres_process(mshPath, fchPath, fchName, angles_dict=fibres_angles)

	# # ----------------------------------------------------------------------------------------------
	# # Calculating fibres on the BiV mesh
	# # ----------------------------------------------------------------------------------------------
	# print(" ## Calculating fibres on the BiV mesh ##")
	# os.system("GlRuleFibers -m "+mshPath+"/BiV --type biv "
	# 					  +"-a "+mshPath+"/uvc/BiV.sol_apba_lap.dat "
	# 					  +"-e "+mshPath+"/uvc/BiV.sol_endoepi_lap.dat "
	# 					  +"-l "+mshPath+"/uvc/BiV.sol_lvendo_lap.dat "
	# 					  +"-r "+mshPath+"/uvc/BiV.sol_rvendo_lap.dat "
	# 					  +"--alpha_endo "+alpha_endo+" "
	# 					  +"--alpha_epi "+alpha_epi+" "
	# 					  +"--beta_endo "+beta_endo+" "
	# 					  +"--beta_epi "+beta_epi+" "
	# 					  +"-o "+mshPath+"/fibres_bayer_"+alpha_endo+"_"+alpha_epi+".lon")

	# # ----------------------------------------------------------------------------------------------
	# # Substituted biv.lon with new fibres
	# # ----------------------------------------------------------------------------------------------
	# print(" ## Substituted biv.lon with new fibres ##")
	# os.system("cp "+mshPath+"/fibres_bayer_"+alpha_endo+"_"+alpha_epi+".lon "+mshPath+"/BiV.lon")

	# # ----------------------------------------------------------------------------------------------
	# # Generating elements centres
	# # ----------------------------------------------------------------------------------------------
	# print(" ## Generating elements centres ##")
	# os.system("GlElemCenters -m "+mshPath+"/BiV -o "+mshPath+"/BiV_elem_centres.pts")

	# # ----------------------------------------------------------------------------------------------
	# # Correcting fibre orientation
	# # ----------------------------------------------------------------------------------------------
	# print(" ## Correcting fibre orientation ##")
	# # os.system("./correct_fibres.py "+mshPath+"/BiV")
	# correct_fibres(os.path.join(mshPath, "BiV"))

	# # ----------------------------------------------------------------------------------------------
	# # Substituted biv.lon with new fibres
	# # ----------------------------------------------------------------------------------------------
	# print(" ## Substituted biv.lon with new fibres ##")
	# os.system("cp "+mshPath+"/BiV_corrected.lon "+mshPath+"/BiV.lon")

	# # ----------------------------------------------------------------------------------------------
	# # Converting for visualisation with Paraview
	# # ----------------------------------------------------------------------------------------------
	# print(" ## Converting for visualisation with Paraview ##")
	# os.system("meshtool convert -imsh="+mshPath+"/BiV -ifmt=carp_txt -ofmt=vtk -omsh="+mshPath+"/BiV_fibres")
 
 	# # ----------------------------------------------------------------------------------------------
	# # Copying myocardium mesh into surfaces folder
	# # ----------------------------------------------------------------------------------------------
	# print(" ## Copying myocardium mesh into surfaces folder ##")
	# # os.system("cp "+heartFolder+"/meshing/myocardium_OUT/myocardium.* "+fchPath)
	# cmd = f'cp {heartFolder}/{args.msh_path_in}.* {fchPath}'
	# run_command_with_capture(cmd, show_output=False)

	# # ----------------------------------------------------------------------------------------------
	# # Inserting in submesh
	# # ----------------------------------------------------------------------------------------------
	# print(" ## Inserting in submesh ##")
	# os.system("meshtool generate fibres -msh="+fchPath+"/"+fchName+" "
	# 						 +"-op=2 "
	# 						 +"-outmsh="+fchPath+"/"+fchName)

	# os.system("meshtool insert submesh -submsh="+mshPath+"/BiV "
	# 						 +"-msh="+fchPath+"/"+fchName+" "
	# 						 +"-outmsh="+fchPath+"/"+fchName+"_bayer_"+alpha_endo+"_"+alpha_epi+" "
	# 						 +"-ofmt=carp_txt")

	# os.system("meshtool convert -imsh="+fchPath+"/"+fchName+"_bayer_"+alpha_endo+"_"+alpha_epi+" "
	# 				  +"-omsh="+fchPath+"/"+fchName+"_bayer_"+alpha_endo+"_"+alpha_epi+" "
	# 				  +"-ofmt=vtk_bin")
 


if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.formatter_class = argparse.ArgumentDefaultsHelpFormatter

    parser.add_argument('--heartFolder', type=str, default=None,
                        help='Provide path to the heart folder')

    parser.add_argument('--mshPath', type=str, default=None,
                        help='Provide path to the mesh to which fibres will be added')

    parser.add_argument('--fchPath', type=str, default=None,
                        help='?')

    parser.add_argument('--fchName', type=str, default=None,
                        help='Provide name of the four chamber mesh')

    parser.add_argument('--CARPFOLDER', type=str, default=None,
                        help='Provide path to CARP')

    parser.add_argument('--alpha_endo', type=str, default=None,
                        help='Provide angle of fibres on endo')

    parser.add_argument('--alpha_epi', type=str, default=None,
                        help='Provide angle of fibres on epi')

    parser.add_argument('--beta_endo', type=str, default=None,
                        help='Provide angle of sheet direction on endo')

    parser.add_argument('--beta_epi', type=str, default=None,
                        help='Provide angle of sheet direction on epi')
    
    parser.add_argument('--msh-path-in', type=str, default='meshing/myocardium_OUT/myocardium')

    args = parser.parse_args()

    main(args)
