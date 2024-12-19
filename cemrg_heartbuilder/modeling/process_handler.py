import logging
import numpy as np
import copy
import os
from tqdm import tqdm

import cemrg_heartbuilder.modeling.file_utils as fu
from cemrg_heartbuilder.common.json_utils import *
from cemrg_heartbuilder.modeling.meshtools_utils import *
from cemrg_heartbuilder.modeling.mesh_utils import *
from cemrg_heartbuilder.common.ioutils import BasicCommands
from cemrg_heartbuilder.modeling.linalg_utils import make_sheet_orthogonal, find_rotation_axes 

from cemrg_heartbuilder.common.config import configure_logging
milog = configure_logging(log_name=__name__) 

def correct_fibres(meshname):
    """Corrects fibre orientation in the mesh"""
    milog.info('Reading mesh fibres...')
    lon = fu.read_lon(f'{meshname}.lon')
    # pts = fu.read_pts(f'{meshname}.pts')
    # elem = fu.read_elem(f'{meshname}.elem')
    milog.info('Done...')

    milog.info('Reading element centres...')
    elemC = fu.read_pts(f'{meshname}_elem_centres.pts')
    milog.info('Done...')

    to_correct = np.where(np.abs(lon[:,2])<1e-6)[0]
    milog.info(f'Found {to_correct.shape[0]} elements to correct')

    lon_corrected = copy.deepcopy(lon)
    good_elements = np.setdiff1d(np.arange(elemC.shape[0]), to_correct, assume_unique=True)
    # for idx in tqdm(to_correct, desc="Correcting fibre orientation..."):
    for idx in to_correct:
        d = np.linalg.norm(elemC[good_elements,:] - elemC[idx,:],axis=1)
        closest = good_elements[np.where(d == np.min(d))[0]]
        lon_corrected[idx,:] = lon[closest,:]

    to_correct = np.where(np.abs(lon_corrected[:,2])<1e-6)[0]
    milog.info(f'Left to correct {to_correct.shape[0]}')
    milog.info('Correcting fibre orientation...')
    np.savetxt(f'{meshname}_corrected.lon',lon_corrected,fmt="%g",header='2',comments='')
    milog.info('Done...')


def extract_surfs(base_dir : str, input_tags_setup : str, apex_septum_setup : str, meshname="meshing/myocardium_OUT/myocardium", debug=False): 
    """Extract surfaces from the mesh using meshtool libraries"""

    input_tags = load_json(input_tags_setup)

    mesh = os.path.join(base_dir, meshname)
    surf_folder = os.path.join(base_dir, "surfaces_uvc/")
    surf_folder_la = os.path.join(base_dir, "surfaces_uvc_LA/")
    surf_folder_ra = os.path.join(base_dir, "surfaces_uvc_RA/")

    list_of_folders = [os.path.join(surf_folder, subf) for subf in ["", "tmp", "BiV"] ]
    list_of_folders += [os.path.join(surf_folder_la, subf) for subf in ["", "tmp", "la"] ]
    list_of_folders += [os.path.join(surf_folder_ra, subf) for subf in ["", "tmp", "ra"] ]

    bcmd = BasicCommands()
    for folder in list_of_folders:
        bcmd.mymkdir(folder)
    
    milog.info("[1] Extract the base")
    milog.info("\t[1.1]Extracting the base")
    meshtool_extract_base(mesh, surf_folder, input_tags)

    milog.info("\t[1.2]Extracting epi, LV endo and RV endo")
    meshtool_extract_surfaces_lv_rv_epi(mesh, surf_folder, input_tags)

    milog.info("\t[1.3]Extracting septum")
    meshtool_extract_septum(mesh, surf_folder, input_tags)

    milog.info("\t[1.4]Mapping surfaces")
    mapping_surfaces(mesh, surf_folder, input_tags)

    milog.info("\t[1.5]Removing the septum")
    remove_sept(mesh, surf_folder)

    milog.info("\t[1.6]Preparing vtx files for UVCs")
    prepare_vtx_for_uvc(surf_folder)

    milog.info("[2] extract surfacs for LA")
    milog.info("\t[2.1]Extracting the LA base")
    meshtool_extract_la_base(mesh, surf_folder_la, input_tags)

    milog.info("\t[2.2]Extracting the LA epi and LA endo")
    meshtool_extract_la_surfaces(mesh, surf_folder_la, input_tags)

    milog.info("\t[2.3]Mapping LA surfaces")
    mapping_surfaces_la(mesh, surf_folder_la, input_tags)

    milog.info("[3]extract surfaces for RA")
    milog.info("\t[3.1]Extracting the RA base")
    meshtool_extract_ra_base(mesh, surf_folder_ra, input_tags)

    milog.info("\t[3.2]Extracting the RA epi and RA endo")
    meshtool_extract_ra_surfaces(mesh, surf_folder_ra, input_tags)

    milog.info("\t[3.3]Mapping surfaces RA")
    mapping_surfaces_ra(mesh, surf_folder_ra, input_tags)

    milog.info("[3] Extracting the BiV mesh")
    milog.info("\t[3.1]Extracting the biventricular mesh ")
    meshtool_extract_biv(mesh, surf_folder, input_tags)

    milog.info("\t[3.2]Mapping vtx files from four-chamber mesh to BiV mesh ")
    meshtool_map_vtx(surf_folder)

    milog.info("\t[3.3]Renaming files ")
    renaming_myo_files(surf_folder)

    milog.info("[4] Extracting the LA mesh")
    milog.info("\t[4.1]Extracting the left atrial mesh")
    meshtool_extract_la_for_UVCs(mesh, surf_folder_la, input_tags)

    milog.info("\t[4.2]Mapping vtx files from four-chamber mesh to left atrial mesh ")
    meshtool_map_vtx_la(surf_folder_la)

    milog.info("\t[4.3]Copying blank files for LA apex and septum ")
    bcmd.mycp(os.path.join(apex_septum_setup, "la.lvapex.vtx"), os.path.join(surf_folder_la, "la/la.lvapex.vtx"), debug)
    bcmd.mycp(os.path.join(apex_septum_setup, "la.rvsept_pt.vtx"), os.path.join(surf_folder_la, "la/la.rvsept_pt.vtx"), debug)

    milog.info("[5] Extracting the RA mesh")
    milog.info("\t[5.1]Extracting the right atrial mesh")
    meshtool_extract_ra_for_UVCs(mesh, surf_folder_ra, input_tags)

    milog.info("\t[5.2]Mapping vtx files from four-chamber mesh to right atrial mesh ")
    meshtool_map_vtx_ra(surf_folder_ra)
    
    milog.info("\t[5.3]Copying blank files for RA apex and septum ")
    bcmd.mycp(os.path.join(apex_septum_setup, "ra.lvapex.vtx"), os.path.join(surf_folder_ra, "ra/ra.lvapex.vtx"), debug)
    bcmd.mycp(os.path.join(apex_septum_setup, "ra.rvsept_pt.vtx"), os.path.join(surf_folder_ra, "ra/ra.rvsept_pt.vtx"), debug)

    milog.info("\t[5.4]Copying blank file for RAA apex")
    raa_apex_template = os.path.join(apex_septum_setup, "raa_apex.txt")
    if not os.path.exists(raa_apex_template) : 
        milog.warning(f"RAA apex template {raa_apex_template} does not exist. Creating a blank file")
        with open(raa_apex_template, "w") as f : 
            f.write("raa_apex\n")

    bcmd.mycp(raa_apex_template, os.path.join(base_dir, "raa_apex.txt"), debug)

def laplace_preparation(endo_surf_path, epi_surf_path, debug) : 
    """Prepares the mesh for the Laplace equation (outside of docker container)""" 
    milog.info("Converting surfaces to vtx files")

    def to_vtx(surf_path, debug) :
        if debug : milog.debug(f"Converting {surf_path} to vtx")
        surf = read_elem(surf_path, el_type='Tr', tags=False)
        vtx = surf2vtx(surf)

        milog.info(f"Writing {surf_path}.vtx")
        fu.write_vtx(f"{surf_path}.vtx", vtx, init_row=2) 
    
    to_vtx(endo_surf_path, debug)
    to_vtx(epi_surf_path, debug)

def surf_to_volume(mesh_path_no_ext, uac_mesh_path_no_ext, endo_fibres_path, epi_fibres_path, endo_epi_laplace, output, debug) :
    """Converts the surface mesh to a volume mesh using the UAC library"""
    bcmd = BasicCommands()
    meshname_3d = mesh_path_no_ext
    meshname_2d = uac_mesh_path_no_ext

    milog.info(f"Converting surface to volume mesh {meshname_3d}")

    milog.info("Mapping endo-epi Laplace solution from nodes to elements")
    laplace_endo2elem(meshname_3d, endo_epi_laplace)

    milog.info("Computing element centres on both meshes (3D/2D)")
    compute_elemCenters(meshname_3d, el_type="Tt")
    compute_elemCenters(meshname_2d, el_type="Tr")

    milog.info("Mapping fibres")
    map_fibres_3d(endo_epi_laplace[:-4]+"_el.dat",
                  meshname_3d+"_elemCenters.pts",
                  meshname_2d+"_elemCenters.pts",
                  endo_fibres_path,
                  epi_fibres_path,
                  output+".lon",
                  map_tr_tt_file=f"{meshname_3d}_endo_to_3d.map")

    milog.info("Finding sheet direction")
    find_transmural_direction(meshname_3d,
                              meshname_2d,
                              meshname_3d+"_elemCenters.pts",
                              meshname_2d+"_elemCenters.pts",
                              meshname_3d+"_transmural.lon")


    find_rotation_axes(output+".lon",
                       meshname_3d+"_transmural.lon",
                       meshname_3d+"_rotation_axes.lon")

    make_sheet_orthogonal(output+".lon",
                          meshname_3d+"_transmural.lon",
                          meshname_3d+"_rotation_axes.lon",
                          output+"_sheet.lon")

    milog.info("Converting to VTK for visualisation")
    bcmd.mycp(f"{meshname_3d}.elem", f"{output}.elem", debug)
    bcmd.mycp(f"{meshname_3d}.pts", f"{output}.pts", debug)

    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(os.path.dirname(output), 'logs'))
    mshtl.convert(f'{output}_sheet', f'{output}_sheet', ifmt='carp_txt', ofmt='vtk')

def create_tags(presim_folder, biv_folder, la_folder, ra_folder, mesh_path_no_ext, input_tags, bb_settings, debug) : 
    """Defines the tags for the mesh"""
    # presim_folder=f"{directory}/pre_simulation"
    bcmd = BasicCommands()
    bcmd.mymkdir(presim_folder)

    input_tags_json = load_json(input_tags)
    bb_settings_json = load_json(bb_settings)

    msh="myocardium"

    milog.info("Setting up folder structure")
    bcmd.mycp(f"{mesh_path_no_ext}.elem", f"{presim_folder}/{msh}.elem", debug)
    bcmd.mycp(f"{mesh_path_no_ext}.pts", f"{presim_folder}/{msh}.pts", debug)
    bcmd.mycp(f"{mesh_path_no_ext}.lon", f"{presim_folder}/{msh}.lon", debug)

    msh_av = f"{msh}_av"
    msh_fec = f"{msh}_av_fec"
    msh_bb = f"{msh}_AV_FEC_BB"

    milog.info("Defining the AV separating plane")
    define_AV_separation(f"{presim_folder}/{msh}.elem", input_tags_json, input_tags_json["AV_plane"], f"{presim_folder}/{msh_av}.elem")

    milog.info("Defining the FEC layer")
    biv_mesh = f"{biv_folder}/BiV"
    zbiv_file = f"{biv_folder}/uvc/BiV.uvc_z.dat" 
    rhobiv_file = f"{biv_folder}/uvc/BiV.uvc_rho.dat"

    define_FEC(f"{presim_folder}/{msh_av}.elem", 
               biv_mesh, zbiv_file, rhobiv_file, 
               f"{presim_folder}/{msh_fec}.elem", 
               input_tags_json["FEC"], 
               include_septum=f"{biv_folder}/BiV.rvsept.surf", 
               FEC_height=bb_settings_json["FEC_height"])
    
    milog.info("Defining the BB area")
    la_mesh=f"{la_folder}/la"
    ra_mesh=f"{ra_folder}/ra"
    zla_file=f"{la_folder}/uvc/la.uvc_z.dat"
    zra_file=f"{ra_folder}/uvc/ra.uvc_z.dat"
    phila_file=f"{la_folder}/uvc/la.uvc_phi.dat"
    phira_file=f"{ra_folder}/uvc/ra.uvc_phi.dat"

    define_BB(f"{presim_folder}/{msh_fec}.elem", 
                la_mesh, ra_mesh, 
                zla_file, zra_file, phila_file, phira_file,
                bb_settings_json, 
                input_tags_json, 
                f"{presim_folder}/{msh_bb}.elem")
    
    bcmd.mycp(f"{presim_folder}/{msh}.pts", f"{presim_folder}/{msh_bb}.pts", debug)
    bcmd.mycp(f"{presim_folder}/{msh}.lon", f"{presim_folder}/{msh_bb}.lon", debug)

    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(os.path.dirname(presim_folder), 'logs'))
    mshtl.convert(f'{presim_folder}/{msh_bb}', f'{presim_folder}/{msh_bb}', ifmt='carp_txt', ofmt='vtk')
    
def surf_presim(directory, la_folder, ra_folder, input_tags_settings, map_settings, fch_apex, fch_sa, code_d, debug) :
    """Surfaces for pre-simulation"""

    bcmd = BasicCommands()
    input_tags_json = load_json(input_tags_settings)
    presim_folder=f"{directory}/pre_simulation"
    msh = "myocardium_AV_FEC_BB"

    msh_path = f"{presim_folder}/{msh}"

    milog.info("Extracting the surface for the pericardium boundary condition")
    meshtool_extract_peri(msh_path, presim_folder, input_tags_json)
    connected_component_to_surface(f"{presim_folder}/peri_surface_CC.part1", f"{presim_folder}/peri_surface.surf", f"{presim_folder}/epicardium_for_sim")
    surf2vtk(msh_path, f"{presim_folder}/epicardium_for_sim.surf", f"{presim_folder}/epicardium_for_sim.vtk") 

    bcmd.myrm(f"{presim_folder}/*CC*")

    milog.info("Extracting the epi and LV/RV/LA/RA endo surfaces")
    bcmd.mymkdir(f"{presim_folder}/surfaces_simulation") 
    meshtool_extract_epi_endo_surfs(msh_path,presim_folder,input_tags_json)

    bcmd.myrm(f"{presim_folder}/surfaces_simulation/surface_heart_CC.*")

    milog.info("Extracting the surfaces of the rings")
    bcmd.mymkdir(f"{presim_folder}/surfaces_simulation/surfaces_rings") 
    meshtool_extract_rings(msh_path, presim_folder, input_tags_json)

    # milog.info("Setting up the pericardium scale...")
    # set_pericardium(msh_path, presim_folder, directory)

    # milog.info("Setting up the pericarsium for the atria ...")
    # la_mesh=f"{la_folder}/la"
    # uvcs=f"{la_mesh}/uvc/" 

    # cmd=f"python3 -u {code_d}/motion_atria_BCs.py --mesh {la_mesh} --uvcs {uvcs} --chamber la --map_settings {map_settings}"
    # if debug: milog.info(f"COMMAND: {cmd}")
    # os.system(cmd)

    # ra_mesh=f"{ra_folder}/ra"
    # uvcs=f"{ra_mesh}/uvc/"

    # cmd=f"python3 -u {code_d}/motion_atria_BCs.py --mesh {ra_mesh} --uvcs {uvcs} --chamber ra --map_settings {map_settings}"
    # if debug: milog.info(f"COMMAND: {cmd}")
    # os.system(cmd)

    # milog.info("Combining the pericardium scaling maps for the ventricles and atria")
    # combine_elem_dats(directory, presim_folder)

    # milog.info("Setting up a folder with the simulation-ready mesh") 
    # setup_sim(directory, presim_folder, fch_apex, fch_sa)

def split_fec(directory, input_tags_setup, lvrv_tags, mesh_path_no_ext, debug=False) : 
    """
    Split the fast endocardial conduction zone (FEC))
    This allows material/fibre properties to be assigned to the LV and RV independently
    """
    bcmd = BasicCommands()
    original_tags_json = load_json(input_tags_setup)
    new_tags_json = load_json(lvrv_tags)

    sim_dir = f"{directory}/sims_folder"
    mshname = "myocardium_AV_FEC_BB"
    separate_FEC_lvrv(mesh_path_no_ext, f"{sim_dir}/{mshname}.elem", 
                      f"{sim_dir}/LV_endo.surf", f"{sim_dir}/RV_endo.surf",
                      f"{sim_dir}/{mshname}_lvrv.elem", original_tags_json, new_tags_json)
    
    bcmd.mycp(f"{sim_dir}/{mshname}.pts", f"{sim_dir}/{mshname}_lvrv.pts", debug)
    bcmd.mycp(f"{sim_dir}/{mshname}.lon", f"{sim_dir}/{mshname}_lvrv.lon", debug)

    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(os.path.dirname(sim_dir), 'logs'))
    mshtl.convert(f'{sim_dir}/{mshname}_lvrv', f'{sim_dir}/{mshname}_lvrv', ifmt='carp_txt', ofmt='vtk')
    
def main_mesh(base_dir, meshname, surface, input_tags_setup, raa_apex_file, output_folder, debug=False) : 
    """
    Moves things around and sets up the endo/epi parts of the mesh.
    Deals with the landmarks of the atria

    
    """

    if surface not in ["epi", "endo"]:
        raise ValueError(f"surface should be either 'epi' or 'endo', not {surface}")
    
    bcmd = BasicCommands(debug=debug)

    mesh = os.path.join(base_dir, meshname)
    input_tags = load_json(input_tags_setup)
    output_folder = os.path.join(base_dir, output_folder)

    la_folder = os.path.join(output_folder, "la")
    biatrial_folder = os.path.join( output_folder, "biatrial")
    ra_folder = os.path.join(output_folder, "ra")

    bcmd.mymkdir(biatrial_folder)
    bcmd.mymkdir(la_folder)
    bcmd.mymkdir(ra_folder)

    meshtool_extract_biatrial(mesh, output_folder, input_tags)
    meshtool_extract_LA(output_folder, input_tags) 
    meshtool_extract_RA(output_folder, input_tags)

    meshtool_extract_surfaces(mesh, output_folder, input_tags, export_sup_inf=True, rm_vv_from_aa=True, surface=surface)
    export_vtk_meshes_caroline(output_folder, raa_apex_file=None, surface=surface)

    landmarks_folder = os.path.join(output_folder, "Landmarks")

    bcmd.mymkdir(landmarks_folder)
    bcmd.mymkdir(os.path.join(landmarks_folder, "LA"))
    bcmd.mymkdir(os.path.join(landmarks_folder, "RA"))

    cp_files = [
        (os.path.join(output_folder, "LA_epi/prodLaLandmarks.txt"), os.path.join(landmarks_folder, "LA/prodRaLandmarks.txt")), 
        (os.path.join(output_folder, "LA_epi/prodLaRegion.txt"), os.path.join(landmarks_folder, "LA/prodRaRegion.txt")), 
        (os.path.join(output_folder, "RA_epi/prodRaLandmarks.txt"),os.path.join(landmarks_folder, "RA/")), 
        (os.path.join(output_folder, "RA_epi/prodRaRegion.txt"), os.path.join(landmarks_folder, "RA/"))
    ]

    for src, dst in cp_files:
        bcmd.mycp(src, dst)

    bcmd.myrm(os.path.join(output_folder, "tmp"))

    recompute_raa_base(output_folder, raa_apex_file, os.path.join(output_folder, "RA_epi/prodRaRegion.txt"), scale=0.001, surface=surface)
    
    scale_landmarks(os.path.join(output_folder, "LA_epi/prodLaLandmarks.txt"), scale=0.001)
    scale_landmarks(os.path.join(output_folder, "LA_epi/prodLaRegion.txt"), scale=0.001)

    cp_files = [
        (os.path.join(output_folder, "LA_epi/prodLaLandmarks.txt"), os.path.join(output_folder, "LA_endo/prodLaLandmarks.txt")), 
        (os.path.join(output_folder, "LA_epi/prodLaRegion.txt"), os.path.join(output_folder, "LA_endo/prodLaRegion.txt")), 
        (os.path.join(output_folder, "LA_epi/prodLaLandmarks.txt"), os.path.join(landmarks_folder, "LA/prodRaLandmarks.txt")), 
        (os.path.join(output_folder, "LA_epi/prodLaRegion.txt"), os.path.join(landmarks_folder, "LA/prodRaRegion.txt")),
        (os.path.join(output_folder,"RA_epi/prodRaLandmarks.txt"),os.path.join(output_folder,"RA_endo/prodRaLandmarks.txt")),
        (os.path.join(output_folder,"RA_epi/prodRaRegion.txt"),os.path.join(output_folder,"RA_endo/prodRaRegion.txt")),
        (os.path.join(output_folder,"RA_epi/prodRaLandmarks.txt"),os.path.join(output_folder,"Landmarks/RA/")),
        (os.path.join(output_folder,"RA_epi/prodRaRegion.txt"),os.path.join(output_folder,"Landmarks/RA/"))
    ]

    for src, dst in cp_files:
        bcmd.mycp(src, dst)

    mshtl = MeshtoolWrapper(debug=debug)
    mshtl.set_log_dir(os.path.join(os.path.dirname(output_folder), 'logs'))
    atria = ["LA", "RA"]
    layer = ["endo", "epi"]
    DIR = lambda x : os.path.join(output_folder, x)

    for a in atria:
        for l in layer:
            mshtl.convert(DIR(f"{a}_{l}/{a}_{l}.vtk"), DIR(f"{a}_{l}/{a}_only"), ofmt='carp_txt')



