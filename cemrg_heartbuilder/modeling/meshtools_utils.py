import os
import sys
import numpy as np
import copy
import meshio

import cemrg_heartbuilder.modeling.mesh_utils as mshu 

from cemrg_heartbuilder.modeling.file_utils import read_nod_eidx, write_surf_caroline, read_elem, read_pts, read_carp_mesh
from cemrg_heartbuilder.modeling.distance_utils import find_landmarks, find_raa_base, find_SVC_IVC_geodesic
from cemrg_heartbuilder.common.ioutils import BasicCommands
from cemrg_heartbuilder.common.CommandRunner import CommandRunner
from cemrg_heartbuilder.common.MeshtoolWrapper import MeshtoolWrapper
from cemrg_heartbuilder.modeling.carp_wrapper import CarpWrapper 

from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def extract_tags(tags_setup ,
                 labels):   
    tags_list = []
    for l in labels:
        if type(tags_setup[l])==int:
            tags_list += [tags_setup[l]]
        elif type(tags_setup[l])==np.ndarray:
            tags_list += list(tags_setup[l])
        else:
            logger.exception("Type not recognised.")
            raise Exception("Type not recognised.")

    return tags_list

def get_tags_from_setup(tags_setup , labels):
        """ Extract tags from setup dictionary """
        tags_list = extract_tags(tags_setup,labels)
        tags_list = [str(t) for t in tags_list]
        tags_list_string = ",".join(tags_list)

        return tags_list_string

def find_and_append(list_of_files, prefix) :
        elements = []
        ix = 0
        is_file = True 
        while is_file :
            elemname = f"{prefix}.part{ix}"
            if f"{elemname}.elem" in list_of_files :
                elements.append(elemname)
            else :
                is_file = False
            ix += 1
        return elements

def keep_n_connected_components(cc_list, folder, keep_n=2) : 
    logger.info(f"Checking connected component size and keeping {keep_n} largest ...")
    if len(cc_list) < keep_n:
        msg = f"Less than {keep_n} connected components found..."
        logger.error(msg)
        raise Exception(msg)

    output_cc_list = []
    cc_size = np.zeros((len(cc_list),),dtype=int)
    for i,cc in enumerate(cc_list):
        surf = read_elem(f"{folder}/{cc}.elem",el_type="Tr",tags=False)
        cc_size[i] = surf.shape[0]
        
    cc_list_old = copy.deepcopy(cc_list)
    sorted_size = np.argsort(cc_size)
    
    for ix in range(keep_n) :
        keep_this = cc_list_old[sorted_size[-ix-1]]
        print(f"Keeping {keep_this}")
        output_cc_list.append(keep_this)
        # cc_list[ix] = keep_this
    
    bcmd = BasicCommands()
    bcmd._verbose = True 
    for ix in range(len(cc_list)-keep_n):
        bcmd.myrm(f"{folder}/{cc_list_old[sorted_size[ix]]}.*")

    return output_cc_list

# meshtool wrappers 
def extract_surface_wrapper(meshname, surf_path, tag_base, ofmt_str='vtk', to_print=True) :
    CHOICES = ['vtk','carp_txt']
    if ofmt_str not in CHOICES:
        logger.exception(f"ofmt_str must be one of {CHOICES}")
        raise Exception(f"ofmt_str must be one of {CHOICES}")
    
    mshtl = MeshtoolWrapper()
    log_dir = os.path.join(os.path.dirname(surf_path), 'logs')
    mshtl.set_log_dir(log_dir)
    mshtl.extract_surface(meshname, surf_path, ofmt=ofmt_str, op_tag_base=tag_base)
    

def extract_mesh_wrapper(meshname, submesh, tag_base, to_print=True) :
    mshtl = MeshtoolWrapper()
    log_dir = os.path.join(os.path.dirname(submesh), 'logs')
    mshtl.set_log_dir(log_dir)
    mshtl.extract_mesh(meshname, f'-tags={tag_base}', submesh, ifmt='carp_txt')
    
def map_wrapper(submesh, files_str, outdir, mode_str='m2s', to_print=True) : 
    mshtl = MeshtoolWrapper()
    log_dir = os.path.join(os.path.dirname(submesh), 'logs')
    mshtl.set_log_dir(log_dir)
    mshtl.map(submesh, files_str, outdir, mode_str)



def meshtool_extract_biatrial(meshname, output_folder, tags_setup, overwrite=False):
    
    process_bool = True
    if os.path.exists(os.path.join(output_folder,'biatrial/biatrial.pts')) and not overwrite:
        process_bool = False
        logger.info('Mesh already found. Not overwriting.')

    if process_bool:
        tags_list_string = get_tags_from_setup(tags_setup,["LA","RA"])

        logger.info("Extracting biatrial mesh...")
        mshtl = MeshtoolWrapper()
        mshtl.set_log_dir(os.path.join(output_folder, 'logs'))
        mshtl.extract_mesh(meshname, f'-tags={tags_list_string}', os.path.join(output_folder, 'biatrial/biatrial'), ifmt='carp_txt')

def meshtool_extract_LA(output_folder, tags_setup, overwrite=False):

    do = True
    if os.path.exists(os.path.join(output_folder, 'la/la.pts')) and not overwrite:
        do = False
        logger.info('Mesh already found. Not overwriting.')

    if do:
        tags_list_string = get_tags_from_setup(tags_setup,["LA"])
        
        logger.info("Extracting LA mesh from biatrial...")  
        extract_mesh_wrapper(os.path.join(output_folder, "biatrial/biatrial"), os.path.join(output_folder, "la/la"), tags_list_string)  

def meshtool_extract_RA(output_folder, tags_setup, overwrite=False):

    do = True
    if os.path.exists(output_folder+'/ra/ra.pts') and not overwrite:
        do = False
        logger.info('Mesh already found. Not overwriting.')

    if do:
        tags_list_string = get_tags_from_setup(tags_setup,["RA"])
        
        logger.info("Extracting RA mesh from biatrial...")
        extract_mesh_wrapper(os.path.join(output_folder, "biatrial/biatrial"), os.path.join(output_folder, "ra/ra"), tags_list_string)

def meshtool_extract_surfaces(meshname, output_folder, tags_setup, export_sup_inf=False, rm_vv_from_aa=False, surface="epi"):
    
    def extract_surface(surf, tag_init, tag_end, conn=":"):
        """ Creates meshtool commands from function inputs """
        return f"meshtool extract surface -msh={meshname} -surf={output_folder}/tmp/{surf} -op={tag_init}{conn}{tag_end} -ofmt=vtk"
    
    log_dir = os.path.join(output_folder, 'logs')
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(log_dir)

    bcmd = BasicCommands()

    tmp_folder = os.path.join(output_folder, "tmp")
    bcmd.mymkdir(tmp_folder)

    TMP = lambda x : os.path.join(tmp_folder, x)

    tag_la_string = get_tags_from_setup(tags_setup,["LA"])
    tag_ra_string = get_tags_from_setup(tags_setup,["RA"])

    aux_la_rm_labels = ["mitral","RSPV","RIPV","LSPV","LIPV","LAA","PV_planes"]
    aux_ra_rm_labels = ["SVC","IVC","tricuspid","VC_planes"]
    if rm_vv_from_aa:
        aux_la_rm_labels.append("LV")
        aux_ra_rm_labels.append("RV")
    
    tag_la_rm_string = get_tags_from_setup(tags_setup,aux_la_rm_labels)
    tag_ra_rm_string = get_tags_from_setup(tags_setup,aux_ra_rm_labels)

    tag_mv_string = get_tags_from_setup(tags_setup,["mitral"])
    tag_tv_string = get_tags_from_setup(tags_setup,["tricuspid"])
    tag_rpv_string = get_tags_from_setup(tags_setup,["RSPV","RIPV"])
    tag_svc_string = get_tags_from_setup(tags_setup,["SVC"])
    tag_lpv_string = get_tags_from_setup(tags_setup,["LSPV","LIPV"])
    tag_ivc_string = get_tags_from_setup(tags_setup,["IVC"])
    tag_pv_planes_string = get_tags_from_setup(tags_setup,["PV_planes"])
    tag_vc_planes_string = get_tags_from_setup(tags_setup,["VC_planes"])
    tag_lv_string = get_tags_from_setup(tags_setup,["LV"])
    tag_rv_string = get_tags_from_setup(tags_setup,["RV"])


    surf_params = [
        ("mitral", "Extracting mitral ring...", tag_mv_string),
        ("rpv", "Extracting right PV ring...", tag_rpv_string),
        ("lpv", "Extracting left PV ring...", tag_lpv_string),
    ]

    for surf_type, msg, my_tag_end in surf_params:
        logger.info(msg)
        mshtl.extract_surface(meshname, TMP(surf_type), op_tag_base=f'{tag_la_string}:{my_tag_end}', ofmt='vtk')



    if export_sup_inf:

        tag_rspv_string = get_tags_from_setup(tags_setup,["RSPV"])
        tag_ripv_string = get_tags_from_setup(tags_setup,["RIPV"])
        tag_lspv_string = get_tags_from_setup(tags_setup,["LSPV"])
        tag_lipv_string = get_tags_from_setup(tags_setup,["LIPV"])
        tag_laa_string = get_tags_from_setup(tags_setup,["LAA"])

        surf_params = [
            ("laa", "Extracting LAA ring...", tag_laa_string),
            ("ripv", "Extracting right inferior PV ring...", tag_ripv_string),
            ("lipv", "Extracting left inferior PV ring...", tag_lipv_string),
            ("rspv", "Extracting right superior PV ring...", tag_rspv_string),
            ("lspv", "Extracting left superior PV ring...", tag_lspv_string)
        ]

        for surf, msg, my_tag_end in surf_params:
            logger.info(msg)
            mshtl.extract_surface(meshname, TMP(surf), op_tag_base=f'{tag_la_string}:{my_tag_end}', ofmt='vtk')
    

    logger.info("Extracting PV planes...")
    mshtl.extract_surface(meshname, TMP("pv_planes"), op_tag_base=f'{tag_la_string}:{tag_pv_planes_string}', ofmt='vtk')

    if export_sup_inf and surface=="endo":

        if "RSPV_vp" not in tags_setup:
            raise Exception("If you want to compute the landmarks on the endocardium, you need to provide separate tags for the valve planes")
        
        tag_rspv_vp_string = get_tags_from_setup(tags_setup,["RSPV_vp"])
        tag_ripv_vp_string = get_tags_from_setup(tags_setup,["RIPV_vp"])
        tag_lspv_vp_string = get_tags_from_setup(tags_setup,["LSPV_vp"])
        tag_lipv_vp_string = get_tags_from_setup(tags_setup,["LIPV_vp"])
        tag_laa_vp_string = get_tags_from_setup(tags_setup,["LAA_vp"])

        surf_params = [
            ("laa_vp", "Extracting LAA valve plane...", tag_laa_vp_string),
            ("ripv_vp", "Extracting right inferior PV valve plane...", tag_ripv_vp_string),
            ("lipv_vp", "Extracting left inferior PV valve plane...", tag_lipv_vp_string),
            ("rspv_vp", "Extracting right superior PV valve plane...", tag_rspv_vp_string),
            ("lspv_vp", "Extracting left superior PV valve plane...", tag_lspv_vp_string)
        ]

        for surf, msg, my_tag_end in surf_params:
            logger.info(msg)
            mshtl.extract_surface(meshname, TMP(surf), op_tag_base=f'{tag_la_string}:{my_tag_end}', ofmt='vtk')
    
    
    logger.info("Extracting LA surface...")
    mshtl.extract_surface(meshname, TMP("la"), op_tag_base=f'{tag_la_string}-{tag_la_rm_string}', ofmt='vtk')

    surf_params = [
        ("la_lv", "Extracting LA and LV intersection...", tag_la_string, tag_lv_string),
        ("tricuspid", "Extracting tricuspid ring...", tag_ra_string, tag_tv_string),
        ("svc", "Extracting SVC ring...", tag_ra_string, tag_svc_string),
        ("ivc", "Extracting IVC ring...", tag_ra_string, tag_ivc_string)
    ]

    for surf, msg, my_tag_init, my_tag_end in surf_params:
        logger.info(msg)
        mshtl.extract_surface(meshname, TMP(surf), op_tag_base=f'{my_tag_init}:{my_tag_end}', ofmt='vtk')



    if surface=="endo":

        if "SVC_vp" not in tags_setup:
            raise Exception("If you want to compute the landmarks on the endocardium, you need to provide separate tags for the valve planes")
        
        tag_svc_vp_string = get_tags_from_setup(tags_setup,["SVC_vp"])
        tag_ivc_vp_string = get_tags_from_setup(tags_setup,["IVC_vp"])

        surf_params = [
            ("svc_vp", "Extracting SVC valve plane...", tag_svc_vp_string),
            ("ivc_vp", "Extracting IVC valve plane...", tag_ivc_vp_string)
        ]

        for surf, msg, my_tag_end in surf_params:
            logger.info(msg)
            mshtl.extract_surface(meshname, TMP(surf), op_tag_base=f'{tag_ra_string}:{my_tag_end}', ofmt='vtk')
    

    surf_params = [
        ("pv_planes", "Extracting PV planes...", tag_la_string, tag_pv_planes_string, ":"),
        ("vc_planes", "Extracting SVC IVC planes...", tag_ra_string, tag_vc_planes_string, ":"),
        ("ra_rv", "Extracting RA and RV intersection...", tag_ra_string, tag_rv_string, ":"),
        ("ra", "Extracting RA surface...", tag_ra_string, tag_ra_rm_string, "-")    
    ]

    for surf, msg, my_tag_init, my_tag_end, my_conn in surf_params:
        logger.info(msg)
        mshtl.extract_surface(meshname, TMP(surf), op_tag_base=f'{my_tag_init}{my_conn}{my_tag_end}', ofmt='vtk')

    logger.info("Extracting LA surface connected components...")
    mshtl.extract_unreachable(TMP("la.surfmesh.vtk"), TMP('la_cc'), ofmt=['vtk', 'carp_txt'])

    logger.info("Extracting RA surface connected components...")
    mshtl.extract_unreachable(TMP("ra.surfmesh.vtk"), TMP('ra_cc'), ofmt=['vtk', 'carp_txt'])

    # Finish extraction of labels, moving on to the next step           
    def id_and_save_endo_epi(cc_list, atrium : str) : 
        
        pts0 = read_pts(TMP(f"{cc_list[0]}.pts"))
        surf0 = read_elem(TMP(f"{cc_list[0]}.elem") ,el_type="Tr",tags=False)

        pts1 = read_pts(TMP(f"{cc_list[1]}.pts"))
        surf1 = read_elem(TMP(f"{cc_list[1]}.elem"), el_type="Tr",tags=False)

        cog0 = np.mean(pts0,axis=0)
        is_outward = np.zeros((surf0.shape[0],),dtype=int)
        for i,t in enumerate(surf0):
            v0 = pts0[t[1],:] - pts0[t[0],:]
            v0 = v0/np.linalg.norm(v0)

            v1 = pts0[t[2],:] - pts0[t[0],:]
            v1 = v1/np.linalg.norm(v1)

            n = np.cross(v0,v1)
            n = n/np.linalg.norm(n)

            dot_prod = np.dot(cog0-pts0[t[0],:],n)

            if dot_prod>0:
                is_outward[i] = 1
        
        if np.sum(is_outward)/surf0.shape[0]>0.7:
            logger.info(f'{cc_list[0]} is the epicardium')
            logger.info(f'{cc_list[1]} is the endocardium')
            endo = 0
            epi = 1
        else:
            logger.info(f'{cc_list[1]} is the epicardium')
            logger.info(f'{cc_list[0]} is the endocardium') 
            endo = 1
            epi = 0
        
        logger.info(f'Renaming {atrium.upper()} connected components...')
        formats = ["nod","eidx","elem","lon","pts"]
        for f in formats:
            bcmd.mymv(TMP(f"{cc_list[endo]}.{f}"), TMP(f"{atrium.lower()}_endo.{f}"))
            bcmd.mymv(TMP(f"{cc_list[epi]}.{f}"), TMP(f"{atrium.lower()}_epi.{f}"))
    
    tmp_files = os.listdir(os.path.join(output_folder, "tmp"))
    la_cc = find_and_append(tmp_files, "la_cc")
    ra_cc = find_and_append(tmp_files, "ra_cc")

    logger.info("Checking connected component size and keeping only the two biggest...")
    la_cc = keep_n_connected_components(la_cc, os.path.join(output_folder, "tmp"), keep_n=2)
    ra_cc = keep_n_connected_components(ra_cc, os.path.join(output_folder, "tmp"), keep_n=2)

    id_and_save_endo_epi(la_cc, "la")
    id_and_save_endo_epi(ra_cc, "ra")

def export_LA_vtk_msh(output_folder,
                      tags_setup):

    tets = read_elem(os.path.join(output_folder, "la/la.elem"),el_type="Tt",tags=False)
    pts = read_pts(os.path.join(output_folder, "la/la.pts"))

    suff_list = ["la","mitral","rpv","lpv","pv_planes","la_lv"]
    surface_list = [ os.path.join(output_folder, "tmp", f"{suff}.surf") for suff in suff_list]
    surface_list_string = ','.join(surface_list)
    
    surface_bia_list = [ os.path.join(output_folder, "biatrial", f"{suff}.surf") for suff in suff_list]
    surface_bia_list_string = ','.join(surface_bia_list)

    logger.info('Mapping surfaces onto biatrial mesh...')
    map_wrapper(os.path.join(output_folder,"biatrial/biatrial"), surface_list_string, os.path.join(output_folder,"biatrial/"), mode_str='m2s')

    logger.info('Mapping surfaces onto LA mesh...')
    map_wrapper(os.path.join(output_folder,"la/la"), surface_bia_list_string, os.path.join(output_folder,"la/"), mode_str='m2s')

    la_tr = read_elem( os.path.join(output_folder,"la/la.surf"),el_type="Tr",tags=False)

    la_endo_eidx = read_nod_eidx(os.path.join(output_folder,"tmp/la_endo.eidx"))
    la_epi_eidx = read_nod_eidx(os.path.join(output_folder,"tmp/la_epi.eidx"))

    la_endo_tr = la_tr[la_endo_eidx,:]
    la_epi_tr = la_tr[la_epi_eidx,:]

    write_surf_caroline(os.path.join(output_folder,"la/la_epi.surf"),la_epi_tr)
    write_surf_caroline(os.path.join(output_folder,"la/la_endo.surf"),la_endo_tr)

    mitral_tr = read_elem(os.path.join(output_folder,"la/mitral.surf"),el_type="Tr",tags=False)
    rpv_tr = read_elem(os.path.join(output_folder,"la/rpv.surf"),el_type="Tr",tags=False)
    lpv_tr = read_elem(os.path.join(output_folder,"la/lpv.surf"),el_type="Tr",tags=False)
    pv_planes_tr = read_elem(os.path.join(output_folder,"la/pv_planes.surf"),el_type="Tr",tags=False)
    la_lv_tr = read_elem(os.path.join(output_folder,"la/la_lv.surf"),el_type="Tr",tags=False,check_format=False)

    la_endo_tr = np.concatenate((la_endo_tr,pv_planes_tr),axis=0)
    la_epi_tr = np.concatenate((la_epi_tr,la_lv_tr),axis=0)

    la_surface_tr = np.concatenate((la_endo_tr,la_epi_tr,mitral_tr,rpv_tr,lpv_tr),axis=0)

    tets_tags = np.zeros((tets.shape[0],),dtype=int)+tags_setup["LA"]["body"]
    surf_tags = np.zeros((la_surface_tr.shape[0],),dtype=int)

    surf_tags[:la_endo_tr.shape[0]] = tags_setup["LA"]["endo"]
    surf_tags[la_endo_tr.shape[0]:la_endo_tr.shape[0]+la_epi_tr.shape[0]] = tags_setup["LA"]["epi"]
    surf_tags[la_endo_tr.shape[0]+la_epi_tr.shape[0]:la_endo_tr.shape[0]+la_epi_tr.shape[0]+mitral_tr.shape[0]] = tags_setup["LA"]["mitral"]
    surf_tags[la_endo_tr.shape[0]+la_epi_tr.shape[0]+mitral_tr.shape[0]:la_endo_tr.shape[0]+la_epi_tr.shape[0]+mitral_tr.shape[0]+rpv_tr.shape[0]] = tags_setup["LA"]["RPV"]
    surf_tags[la_endo_tr.shape[0]+la_epi_tr.shape[0]+mitral_tr.shape[0]+rpv_tr.shape[0]:] = tags_setup["LA"]["LPV"]

    msh = meshio.Mesh(pts,
                      [('tetra',tets),('triangle',la_surface_tr)],
                      cell_data={'Ids': [tets_tags,surf_tags]}) 

    msh.write(os.path.join(output_folder,"la/la_tag.vtu"))

def export_vtk_meshes_caroline(output_folder, raa_apex_file=None, scale_factor=1.0, surface="epi"):
    def placeholder_point_string(point_id:str) -> str : 
        return f'{point_id}_x,{point_id}_y,{point_id}_z'
    
    FILETYPE_DICT = {
        'la' :  {
            'landmarks' : (
                'prodLaLandmarks.txt', 
                ['LSPV', 'RSPV', 'LW', 'FO', 'LSPV_POST', 'RSPV_POST']
            ), 
            'region' : (
                'prodLaRegion.txt', 
                ['RSPV', 'RIPV_BOTTOM', 'LIPV_BOTTOM', 'LSPV', 'LAA', 'LAA']
            )},
        'ra' :  {
            'landmarks' :  (
                'prodRaLandmarks.txt', 
                ['SVC_ANT', 'IVC_BOTTOM', 'SEPTUM', 'LW', 'SVC_POST', 'IVC_TOP']
            ), 
            'region' : (
                'prodRaRegion.txt', 
                ['IVC', 'CS', 'ROOF', 'LW', 'SVC', 'RAA_TIP', 'RAA_BASE']
                )}
    }
    def placeholder_file(ofolder, atrium, filetype) : 
        if atrium not in ['la','ra']:
            raise Exception("Atrium must be 'la' or 'ra'")
        
        if filetype not in ['landmarks','region']:
            raise Exception("Filetype must be 'landmarks' or 'region'")
        
        
        fname = FILETYPE_DICT[atrium][filetype][0]
        point_ids = FILETYPE_DICT[atrium][filetype][1]
        filepath = os.path.join(ofolder, atrium, fname) 

        if not os.path.exists(filepath):
            with open(filepath, 'w') as f : 
                for pid in point_ids : 
                    f.write(placeholder_point_string(pid) + '\n')
            logger.warning(f"Created placeholder file {filepath}. Please fill in the correct landmark coordinates.")

    tets = read_elem(os.path.join(output_folder,"la/la.elem"),el_type="Tt",tags=False)
    pts = read_pts(os.path.join(output_folder,"la/la.pts"))

    surface_names = ["la", "mitral", "ripv", "rspv", "lipv", "lspv", "laa", "pv_planes", "la_lv"]
    if surface=="endo":
        surface_names += ["ripv_vp", "rspv_vp", "lipv_vp", "lspv_vp", "laa_vp"]
    
    surface_list = [os.path.join(output_folder, f"tmp/{name}.surf") for name in surface_names]
    surface_list_string = ','.join(surface_list)

    surface_bia_list = [os.path.join(output_folder, f"biatrial/{name}.surf") for name in surface_names]
    surface_bia_list_string = ','.join(surface_bia_list)

    logger.info('Mapping surfaces onto biatrial mesh...')
    map_wrapper(f"{output_folder}/biatrial/biatrial", surface_list_string, f"{output_folder}/biatrial/", mode_str='m2s')

    logger.info('Mapping surfaces onto LA mesh...')
    map_wrapper(f"{output_folder}/la/la", surface_bia_list_string, f"{output_folder}/la/", mode_str='m2s')

    la_tr = read_elem(os.path.join(output_folder,"la/la.surf"),el_type="Tr",tags=False,check_format=False)

    la_endo_eidx = read_nod_eidx(os.path.join(output_folder,"tmp/la_endo.eidx"))
    la_epi_eidx = read_nod_eidx(os.path.join(output_folder,"tmp/la_epi.eidx"))

    la_endo_tr = la_tr[la_endo_eidx,:]
    la_epi_tr = la_tr[la_epi_eidx,:]

    write_surf_caroline(os.path.join(output_folder,"la/la_epi.surf"),la_epi_tr)
    write_surf_caroline(os.path.join(output_folder,"la/la_endo.surf"),la_endo_tr)

    tets = read_elem(os.path.join(output_folder,"ra/ra.elem"),el_type="Tt",tags=False)
    pts = read_pts(os.path.join(output_folder,"ra/ra.pts"))
    
    surface_names = ["ra", "tricuspid", "svc", "ivc", "vc_planes", "ra_rv"]
    if surface=="endo":
        surface_names += ["svc_vp", "ivc_vp"]

    surface_list = [os.path.join(output_folder, f"tmp/{name}.surf") for name in surface_names]
    surface_list_string = ','.join(surface_list)

    surface_bia_list = [os.path.join(output_folder, f"biatrial/{name}.surf") for name in surface_names]
    surface_bia_list_string = ','.join(surface_bia_list)

    logger.info('Mapping surfaces onto biatrial mesh...')
    map_wrapper(f"{output_folder}/biatrial/biatrial", surface_list_string, f"{output_folder}/biatrial/", mode_str='m2s')

    logger.info('Mapping surfaces onto RA mesh...')
    map_wrapper(f"{output_folder}/ra/ra", surface_bia_list_string, f"{output_folder}/ra/", mode_str='m2s')

    ra_tr = read_elem(os.path.join(output_folder,"ra/ra.surf"),el_type="Tr",tags=False,check_format=False)

    ra_endo_eidx = read_nod_eidx(os.path.join(output_folder,"tmp/ra_endo.eidx"))
    ra_epi_eidx = read_nod_eidx(os.path.join(output_folder,"tmp/ra_epi.eidx"))

    ra_endo_tr = ra_tr[ra_endo_eidx,:]
    ra_epi_tr = ra_tr[ra_epi_eidx,:]

    ra_rv_tr = read_elem(os.path.join(output_folder, "ra/ra_rv.surf"),el_type="Tr",tags=False,check_format=False)
    ra_epi_tr = np.concatenate((ra_epi_tr,ra_rv_tr),axis=0)

    write_surf_caroline(os.path.join(output_folder, "ra/ra_epi.surf"),ra_epi_tr)
    write_surf_caroline(os.path.join(output_folder, "ra/ra_endo.surf"),ra_endo_tr)

    logger.info('Finding LA and RA landmarks...')

    try : 
        find_landmarks(output_folder, surface=surface, scale_factor=scale_factor, raa_apex_file=raa_apex_file)
    except Exception as e:
        msg = "Error when computing landmarks. Creating placeholder files for LA and RA landmarks and regions."
        placeholder_file(output_folder, 'la', 'landmarks')
        placeholder_file(output_folder, 'la', 'region')
        placeholder_file(output_folder, 'ra', 'landmarks')
        placeholder_file(output_folder, 'ra', 'region')

        logger.error(msg)
        

    logger.info('Organising folders...')

    landmarks_dic = {
        'LA_endo' : [f"la/{fn}" for fn in ['prodLaLandmarks.txt','prodLaRegion.txt']], 
        'LA_epi' : [f"la/{fn}" for fn in ['prodLaLandmarks.txt','prodLaRegion.txt']],
        'RA_endo' : [f"ra/{fn}" for fn in ['prodRaLandmarks.txt','prodRaRegion.txt']],
        'RA_epi' : [f"ra/{fn}" for fn in ['prodRaLandmarks.txt','prodRaRegion.txt']]
    }

    bcmd = BasicCommands()
    log_dir = os.path.join(output_folder, 'logs')
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(log_dir)

    for key in landmarks_dic.keys(): 
        bcmd.mymkdir(os.path.join(output_folder,key))
        for fn in landmarks_dic[key] : 
            bcmd.mycp(os.path.join(output_folder,fn), os.path.join(output_folder,f"{key}/"))

    for a in ["la","ra"]:
        for l in ["endo","epi"]:
            mshtl.convert(f"{output_folder}/tmp/{a}_{l}", f"{output_folder}/{a.upper()}_{l}/{a.upper()}_{l}", ifmt='', ofmt='vtk_polydata')
    

def recompute_raa_base(output_folder, raa_apex_file, landmarks_file, scale=1.0, surface="epi"):
    
    if os.path.exists(raa_apex_file):
            landmarks_raa_apex = np.loadtxt(raa_apex_file)
            landmark_raa_base = find_raa_base(output_folder,landmarks_raa_apex,surface=surface)
            landmarks_raa_apex = np.reshape(landmarks_raa_apex,(1,3))
            region_landmarks_raa = np.concatenate((landmarks_raa_apex,landmark_raa_base),axis=0)
    else:
        raise Exception("Cannot find apex file.")

    region_landmarks = np.loadtxt(landmarks_file,dtype=float,delimiter=',')
    region_landmarks[-2:,:] = region_landmarks_raa
    np.savetxt(landmarks_file,region_landmarks*scale,delimiter=',')

def scale_landmarks(landmarks_file, scale=1.0):

    landmarks = np.loadtxt(landmarks_file,dtype=float,delimiter=',')
    np.savetxt(landmarks_file,landmarks*scale,delimiter=',')

def export_RA_vtk_msh(output_folder, tags_setup, r_geodesic=1000.0):

    tets = read_elem(os.path.join(output_folder, "ra/ra.elem"),el_type="Tt",tags=False)
    pts = read_pts(os.path.join(output_folder, "ra/ra.pts"))
    
    suff_list = ["ra","tricuspid","svc","ivc","vc_planes","ra_rv"]
    surface_list = [os.path.join(output_folder, "tmp", f"{suff}.surf") for suff in suff_list]
    surface_list_string = ','.join(surface_list)

    surface_bia_list = [os.path.join(output_folder, "biatrial", f"{suff}.surf") for suff in suff_list]
    surface_bia_list_string = ','.join(surface_bia_list)

    logger.info('Mapping surfaces onto biatrial mesh...')
    map_wrapper(os.path.join(output_folder, "biatrial/biatrial"), surface_list_string, os.path.join(output_folder, "biatrial/"), mode_str='m2s')

    logger.info('Mapping surfaces onto RA mesh...')
    map_wrapper(os.path.join(output_folder, "ra/ra"), surface_bia_list_string, os.path.join(output_folder, "ra/"), mode_str='m2s')

    ra_tr = read_elem(os.path.join(output_folder, "ra/ra.surf"),el_type="Tr",tags=False)

    ra_endo_eidx = read_nod_eidx(os.path.join(output_folder, "tmp/ra_endo.eidx"))
    ra_epi_eidx = read_nod_eidx(os.path.join(output_folder, "tmp/ra_epi.eidx"))

    ra_endo_tr = ra_tr[ra_endo_eidx,:]
    ra_epi_tr = ra_tr[ra_epi_eidx,:]

    write_surf_caroline(os.path.join(output_folder, "ra/ra_epi.surf"),ra_epi_tr)
    write_surf_caroline(os.path.join(output_folder, "ra/ra_endo.surf"),ra_endo_tr)

    tricuspid_tr = read_elem(os.path.join(output_folder, "ra/tricuspid.surf"),el_type="Tr",tags=False)
    svc_tr = read_elem(os.path.join(output_folder, "ra/svc.surf"),el_type="Tr",tags=False)
    ivc_tr = read_elem(os.path.join(output_folder, "ra/ivc.surf"),el_type="Tr",tags=False)
    vc_planes_tr = read_elem(os.path.join(output_folder, "ra/vc_planes.surf"),el_type="Tr",tags=False)
    ra_rv_tr = read_elem(os.path.join(output_folder, "ra/ra_rv.surf"),el_type="Tr",tags=False)

    ra_endo_tr = np.concatenate((ra_endo_tr,vc_planes_tr),axis=0)
    ra_epi_tr = np.concatenate((ra_epi_tr,ra_rv_tr),axis=0)

    ra_surface_tr = np.concatenate((ra_endo_tr,ra_epi_tr,tricuspid_tr,svc_tr,ivc_tr),axis=0)

    logger.info("Extracting points for SVC IVC geodesic...")
    idx_geodesic,anterior_posterior_tag = find_SVC_IVC_geodesic(output_folder,r_geodesic=r_geodesic)
    tags_ra_epi = np.zeros((ra_epi_tr.shape[0],),dtype=int)+tags_setup["RA"]["epi"]
    tags_ra_epi[idx_geodesic] = tags_setup["RA"]["roof_line"]

    tricuspid_ant_post_tag = np.zeros((tricuspid_tr.shape[0],),dtype=int)+tags_setup["RA"]["tricuspid_anterior"]
    tricuspid_ant_post_tag[np.where(anterior_posterior_tag==1)[0]] = tags_setup["RA"]["tricuspid_posterior"]

    tets_tags = np.zeros((tets.shape[0],),dtype=int)+tags_setup["RA"]["body"]
    surf_tags = np.zeros((ra_surface_tr.shape[0],),dtype=int)

    surf_tags[:ra_endo_tr.shape[0]] = tags_setup["RA"]["endo"]
    surf_tags[ra_endo_tr.shape[0]:ra_endo_tr.shape[0]+ra_epi_tr.shape[0]] = tags_ra_epi
    surf_tags[ra_endo_tr.shape[0]+ra_epi_tr.shape[0]:ra_endo_tr.shape[0]+ra_epi_tr.shape[0]+tricuspid_tr.shape[0]] = tricuspid_ant_post_tag
    surf_tags[ra_endo_tr.shape[0]+ra_epi_tr.shape[0]+tricuspid_tr.shape[0]:ra_endo_tr.shape[0]+ra_epi_tr.shape[0]+tricuspid_tr.shape[0]+svc_tr.shape[0]] = tags_setup["RA"]["SVC"]
    surf_tags[ra_endo_tr.shape[0]+ra_epi_tr.shape[0]+tricuspid_tr.shape[0]+svc_tr.shape[0]:] = tags_setup["RA"]["IVC"]

    msh = meshio.Mesh(pts,
                      [('tetra',tets),('triangle',ra_surface_tr)],
                      cell_data={'Ids': [tets_tags,surf_tags]}) 

    msh.write(os.path.join(output_folder, "ra/ra_tag.vtu"))

def meshtool_extract_base(mesh,surf_folder,input_tags):

    tags_list_vent_string = get_tags_from_setup(input_tags, ["LV","RV"])
    tags_list_VPs_string = get_tags_from_setup(input_tags, ["MV","TV","AV","PV"])

    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(surf_folder, 'logs'))
    mshtl.extract_surface(mesh, os.path.join(surf_folder, "tmp/myocardium.base"), ofmt='vtk', op_tag_base=f"{tags_list_vent_string}:{tags_list_VPs_string}")

def meshtool_extract_surfaces_lv_rv_epi(mesh,surf_folder,input_tags):

    tags_list_vent = extract_tags(input_tags,["LV","RV"])
    tags_list_vent_string = get_tags_from_setup(input_tags, ["LV","RV"])
    tags_list_VPs_string = get_tags_from_setup(input_tags, ["MV","TV","AV","PV", "PArt"])

    log_dir = os.path.join(surf_folder, 'logs')
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(log_dir)

    tmp_folder = os.path.join(surf_folder, "tmp")
    epi_endo_name = os.path.join(tmp_folder, 'epi_endo')

    mshtl.extract_surface(mesh, epi_endo_name, ofmt='vtk', op_tag_base=f"{tags_list_vent_string}-{tags_list_VPs_string}")
    mshtl.extract_unreachable(f"{epi_endo_name}.surfmesh", f"{epi_endo_name}_CC", ofmt=['vtk', 'carp_txt'], ifmt='vtk')

    tmp_files = os.listdir(tmp_folder)
    epi_endo_CC = find_and_append(tmp_files, "epi_endo_CC")
    epi_endo_CC = keep_n_connected_components(epi_endo_CC, tmp_folder, keep_n=3)

    # Find CoGs of surfaces
    pts0, surf0 = read_carp_mesh(os.path.join(tmp_folder, epi_endo_CC[0]), elem_type="Tr", read_tags=False)
    pts1, surf1 = read_carp_mesh(os.path.join(tmp_folder, epi_endo_CC[1]), elem_type="Tr", read_tags=False)
    pts2, surf2 = read_carp_mesh(os.path.join(tmp_folder, epi_endo_CC[2]), elem_type="Tr", read_tags=False)

    cog0 = np.mean(pts0,axis=0)
    cog1 = np.mean(pts1,axis=0)
    cog2 = np.mean(pts2,axis=0)

    # Find CoG for LV blood pool
    mesh_pts, mesh_elem = read_carp_mesh(mesh, elem_type="Tt", read_tags=True)

    lv_pts_idx = []
    for i,e in enumerate(mesh_elem):
        if e[4] == int(tags_list_vent[0]):  
            lv_pts_idx.extend([int(e[0]), int(e[1]), int(e[2]), int(e[3])])
    
    lv_pts_idx = np.unique(lv_pts_idx)
    lv_pts = mesh_pts[lv_pts_idx]

    cog_lv = np.mean(lv_pts,axis=0)

    # Finding distance between surface CoGs and LV_BP CoG
    dist0 = np.linalg.norm(cog_lv - cog0)
    dist1 = np.linalg.norm(cog_lv - cog1)
    dist2 = np.linalg.norm(cog_lv - cog2)


    epi_found = False
    count = 0
    surfs_dict = {0: (pts0, surf0, dist0), 1: (pts1, surf1, dist1), 2: (pts2, surf2, dist2)}
    while not epi_found or count < 3:
        wortking_pts = surfs_dict[count][0]
        working_surf = surfs_dict[count][1]
        is_outward = np.zeros((working_surf.shape[0],),dtype=int)

        for i,t in enumerate(working_surf):
            p0, p1, p2 = wortking_pts[t[0]], wortking_pts[t[1]], wortking_pts[t[2]]
            v0 = p1 - p0
            v0 /= np.linalg.norm(v0)

            v1 = p2 - p0
            v1 /= np.linalg.norm(v1)

            n = np.cross(v0,v1)
            n /= np.linalg.norm(n)

            dot_prod = np.dot(cog0 - p0,n) 
            is_outward[i] = 1 if dot_prod < 0 else 0

        if np.sum(is_outward)/working_surf.shape[0] > 0.7:
            epi_found = True
            epi = count
            lv_endo = (count + 1) % 3
            rv_endo = (count + 2) % 3

            # check distances
            if surfs_dict[lv_endo][2] > surfs_dict[rv_endo][2]:
                lv_endo, rv_endo = rv_endo, lv_endo
            
            logger.info(f'{epi_endo_CC[epi]} is the epicardium [{epi}]')
            logger.info(f'{epi_endo_CC[lv_endo]} is the LV endocardium [{lv_endo}]')
            logger.info(f'{epi_endo_CC[rv_endo]} is the RV endocardium [{rv_endo}]')
        
        count += 1

    if not epi_found:
        logger.exception("Surfaces could not be identified. Program terminated.")
        raise Exception("Surfaces could not be identified. Program terminated.")

    logger.info('Renaming connected components...')
    formats = ["nod","eidx","elem","lon","pts"]
    pairs = [(epi, "epi"), (lv_endo, "lvendo"), (rv_endo, "rvendo")]
    bcmd = BasicCommands()
    for f in formats:
        for ix, name in pairs:
            bcmd.mymv(os.path.join(tmp_folder, f"{epi_endo_CC[ix]}.{f}"), os.path.join(tmp_folder, f"myocardium.{name}.{f}"))

def meshtool_extract_septum(mesh,surf_folder,input_tags):

    bcmd = BasicCommands()
    log_dir = os.path.join(surf_folder, 'logs')
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(log_dir)

    tags_list_lv_string = get_tags_from_setup(input_tags, ["LV"])
    tags_list_remove_string = get_tags_from_setup(input_tags, ["RV","RA","PArt"])
    
    rvsept_name = f"{surf_folder}/tmp/myocardium.rvsept" 
    mshtl.extract_surface(mesh, rvsept_name, ofmt='vtk', op_tag_base=f"{tags_list_lv_string}-{tags_list_remove_string}")
    mshtl.extract_unreachable(f"{rvsept_name}.surfmesh", f"{rvsept_name}_CC", ofmt=['vtk', 'carp_txt'], ifmt='vtk')

    tmp_files = os.listdir(os.path.join(surf_folder, "tmp"))
    rvsept_CC = find_and_append(tmp_files, "myocardium.rvsept_CC")

    logger.info("Checking connected component size and keeping only the 2 biggest...")
    CC_size = np.zeros((len(rvsept_CC),),dtype=int)
    for i,CC in enumerate(rvsept_CC):
        surf = read_elem(os.path.join(surf_folder, "tmp", f"{CC}.elem"),el_type="Tr",tags=False)
        CC_size[i] = surf.shape[0]
    
    rvsept_CC_old = copy.deepcopy(rvsept_CC)
    sorted_size = np.argsort(CC_size)
    rvsept_CC[0] = rvsept_CC_old[sorted_size[-1]]
    rvsept_CC[1] = rvsept_CC_old[sorted_size[-2]]

    if len(rvsept_CC)>2:
        for i in range(len(rvsept_CC)-2):
            pass
    

    logger.info('Renaming connected components...')
    formats = ["nod","eidx","elem","lon","pts"]
    for f in formats:
        bcmd.mymv(os.path.join(surf_folder, "tmp", f"{rvsept_CC[0]}.{f}"), os.path.join(surf_folder, "tmp", f"lvepi.{f}"))
        bcmd.mymv(os.path.join(surf_folder, "tmp", f"{rvsept_CC[1]}.{f}"), os.path.join(surf_folder, "tmp", f"myocardium.rvsept.{f}"))
    
def meshtool_extract_la_base(mesh,surf_folder,input_tags):

    tags_list_la_string = get_tags_from_setup(input_tags, ["LA"])
    tags_list_lv_string = get_tags_from_setup(input_tags, ["LV"])
    tags_list_mv_string = get_tags_from_setup(input_tags, ["MV"])

    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(surf_folder, 'logs'))
    mshtl.extract_surface(mesh, os.path.join(surf_folder, "tmp/la.base"), ofmt='vtk', op_tag_base=f"{tags_list_la_string}:{tags_list_mv_string},{tags_list_lv_string}")

def meshtool_extract_la_surfaces(mesh,surf_folder,input_tags):

    tags_list_la_string = get_tags_from_setup(input_tags, ["LA"])
    tags_list_lv_string = get_tags_from_setup(input_tags, ["LV"])
    tags_list_VPs_string = get_tags_from_setup(input_tags, ["MV","TV","AV","PV","LSPV","LIPV","RSPV","RIPV","LAA","SVC","IVC"])
    tags_list_rings_string = get_tags_from_setup(input_tags, ["LSPV_ring","LIPV_ring","RSPV_ring","RIPV_ring","LAA_ring","SVC_ring","IVC_ring"])

    bcmd = BasicCommands()
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(surf_folder, 'logs'))
    
    tmp_folder = os.path.join(surf_folder, "tmp")
    epi_endo_name = os.path.join(tmp_folder, 'epi_endo')
    mshtl.extract_surface(mesh, epi_endo_name, ofmt='vtk', op_tag_base=f"{tags_list_la_string}-{tags_list_lv_string},{tags_list_VPs_string},{tags_list_rings_string}")
    mshtl.extract_unreachable(f"{epi_endo_name}.surfmesh", f"{epi_endo_name}_CC", ofmt=['vtk', 'carp_txt'], ifmt='vtk')

    tmp_files = os.listdir(tmp_folder)
    epi_endo_CC = find_and_append(tmp_files, "epi_endo_CC")
    epi_endo_CC = keep_n_connected_components(epi_endo_CC, tmp_folder, keep_n=2)

    if len(epi_endo_CC) < 2:
        logger.exception("Could not find 2 connected components. Program terminated.")
        raise Exception("Could not find 2 connected components. Program terminated.")

    # Find CoGs of surfaces
    pts0 = read_pts(os.path.join(tmp_folder, f"{epi_endo_CC[0]}.pts"))
    surf0 = read_elem(os.path.join(tmp_folder, f"{epi_endo_CC[0]}.elem"),el_type="Tr",tags=False)

    pts1 = read_pts(os.path.join(tmp_folder, f"{epi_endo_CC[1]}.pts"))
    surf1 = read_elem(os.path.join(tmp_folder, f"{epi_endo_CC[1]}.elem"),el_type="Tr",tags=False)

    cog0 = np.mean(pts0,axis=0)
    cog1 = np.mean(pts1,axis=0)

    ######## Checking orientation of surface normals on surf0 ########
    is_outward = np.zeros((surf0.shape[0],),dtype=int)
    for i,t in enumerate(surf0):
        v0 = pts0[t[1],:] - pts0[t[0],:]
        v0 = v0/np.linalg.norm(v0)

        v1 = pts0[t[2],:] - pts0[t[0],:]
        v1 = v1/np.linalg.norm(v1)

        n = np.cross(v0,v1)
        n = n/np.linalg.norm(n)

        dot_prod = np.dot(cog0-pts0[t[0],:],n)

        if dot_prod<0:
            is_outward[i] = 1

    if np.sum(is_outward)/surf0.shape[0]>0.7:
        logger.info(f'{epi_endo_CC[0]} is the epicardium')
        logger.info(f'{epi_endo_CC[1]} is the endocardium')
        epi=0
        endo=1
    else:
        logger.info(f'{epi_endo_CC[0]} is the endocardium')
        logger.info(f'{epi_endo_CC[1]} is the epicardium')
        endo=0
        epi=1

    logger.info('Renaming connected components...')
    formats = ["nod","eidx","elem","lon","pts"]
    for f in formats:
        bcmd.mymv(os.path.join(tmp_folder, f"{epi_endo_CC[epi]}.{f}"), os.path.join(tmp_folder, f"la.epi.{f}"))
        bcmd.mymv(os.path.join(tmp_folder, f"{epi_endo_CC[endo]}.{f}"), os.path.join(tmp_folder, f"la.lvendo.{f}"))

def meshtool_extract_ra_base(mesh,surf_folder,input_tags):
    tags_list_ra_string = get_tags_from_setup(input_tags, ["RA"])
    tags_list_rv_string = get_tags_from_setup(input_tags, ["RV"])
    tags_list_tv_string = get_tags_from_setup(input_tags, ["TV"])

    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(surf_folder, 'logs'))
    mshtl.extract_surface(mesh, os.path.join(surf_folder, "tmp/ra.base"), ofmt='vtk', op_tag_base=f"{tags_list_ra_string}:{tags_list_tv_string},{tags_list_tv_string}")

def meshtool_extract_ra_surfaces(mesh,surf_folder,input_tags):
    tags_list_ra_string = get_tags_from_setup(input_tags, ["RA"])
    tags_list_rv_string = get_tags_from_setup(input_tags, ["RV"])
    tags_list_VPs_string = get_tags_from_setup(input_tags, ["MV","TV","AV","PV","LSPV","LIPV","RSPV","RIPV","LAA","SVC","IVC"])
    tags_list_rings_string = get_tags_from_setup(input_tags, ["LSPV_ring","LIPV_ring","RSPV_ring","RIPV_ring","LAA_ring","SVC_ring","IVC_ring"])

    tmp_folder = os.path.join(surf_folder, "tmp")
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(surf_folder, 'logs'))

    epi_endo_name = os.path.join(tmp_folder, 'epi_endo')
    mshtl.extract_surface(mesh, epi_endo_name, ofmt='vtk', op_tag_base=f"{tags_list_ra_string}-{tags_list_rv_string},{tags_list_VPs_string},{tags_list_rings_string}")
    mshtl.extract_unreachable(f"{epi_endo_name}.surfmesh", f"{epi_endo_name}_CC", ofmt=['vtk', 'carp_txt'], ifmt='vtk')

    tmp_files = os.listdir(tmp_folder)
    epi_endo_CC = find_and_append(tmp_files, "epi_endo_CC")
    epi_endo_CC = keep_n_connected_components(epi_endo_CC, tmp_folder, keep_n=2)

    if len(epi_endo_CC) < 2:
        logger.exception("Could not find 2 connected components. Program terminated.")
        raise Exception("Could not find 2 connected components. Program terminated.")

    # Find CoGs of surfaces
    pts0 = read_pts(os.path.join(tmp_folder, f"{epi_endo_CC[0]}.pts"))
    surf0 = read_elem(os.path.join(tmp_folder, f"{epi_endo_CC[0]}.elem"),el_type="Tr",tags=False)

    pts1 = read_pts(os.path.join(tmp_folder, f"{epi_endo_CC[1]}.pts"))
    surf1 = read_elem(os.path.join(tmp_folder, f"{epi_endo_CC[1]}.elem"),el_type="Tr",tags=False)

    cog0 = np.mean(pts0,axis=0)
    cog1 = np.mean(pts1,axis=0)

    ######## Checking orientation of surface normals on surf0 ########
    is_outward = np.zeros((surf0.shape[0],),dtype=int)
    for i,t in enumerate(surf0):
        v0 = pts0[t[1],:] - pts0[t[0],:]
        v0 = v0/np.linalg.norm(v0)

        v1 = pts0[t[2],:] - pts0[t[0],:]
        v1 = v1/np.linalg.norm(v1)

        n = np.cross(v0,v1)
        n = n/np.linalg.norm(n)

        dot_prod = np.dot(cog0-pts0[t[0],:],n)

        if dot_prod<0:
            is_outward[i] = 1

    if np.sum(is_outward)/surf0.shape[0]>0.7:
        logger.info(f'{epi_endo_CC[0]} is the epicardium')
        logger.info(f'{epi_endo_CC[1]} is the endocardium')
        epi=0
        endo=1
    else:
        logger.info(f'{epi_endo_CC[0]} is the endocardium')
        logger.info(f'{epi_endo_CC[1]} is the epicardium')
        endo=0
        epi=1

    logger.info('Renaming connected components...')
    formats = ["nod","eidx","elem","lon","pts"]
    bcmd = BasicCommands()
    for f in formats:
        bcmd.mymv(os.path.join(tmp_folder, f"{epi_endo_CC[epi]}.{f}"), os.path.join(tmp_folder, f"ra.epi.{f}"))
        bcmd.mymv(os.path.join(tmp_folder, f"{epi_endo_CC[endo]}.{f}"), os.path.join(tmp_folder, f"ra.lvendo.{f}"))

def mapping_surfaces(mesh,surf_folder,input_tags):
    tmp_folder = os.path.join(surf_folder, "tmp")
    files_list = [
        ("myocardium.epi", "epi_endo.surf"),
        ("myocardium.lvendo", "epi_endo.surf"),
        ("myocardium.rvendo", "epi_endo.surf"),
        ("lvepi", "myocardium.rvsept.surf"), 
        ("myocardium.rvsept", "myocardium.rvsept.surf")
    ]
    for eidx, input_surf in files_list :
        mshu.connected_component_to_surface(os.path.join(tmp_folder, eidx), os.path.join(tmp_folder, input_surf), os.path.join(tmp_folder, eidx))
    
    fname = os.path.join(tmp_folder, "myocardium.epi")
    mshu.surf2vtk(mesh,f"{fname}.surf",f"{fname}.vtk")

def mapping_surfaces_la(mesh,surf_folder,input_tags):
    files_list = ["la.epi", "la.lvendo"]
    for eidx in files_list :
        mshu.connected_component_to_surface(os.path.join(surf_folder, "tmp", eidx), os.path.join(surf_folder, "tmp", "epi_endo.surf"), os.path.join(surf_folder, "tmp", eidx))

    for eidx in files_list :
        fname = os.path.join(surf_folder, "tmp", eidx)
        mshu.surf2vtk(mesh,f"{fname}.surf",f"{fname}.vtk")

def mapping_surfaces_ra(mesh,surf_folder,input_tags):
    files_list = ["ra.epi", "ra.lvendo"]
    for eidx in files_list :
        mshu.connected_component_to_surface(os.path.join(surf_folder, "tmp", eidx), os.path.join(surf_folder, "tmp", "epi_endo.surf"), os.path.join(surf_folder, "tmp", eidx))

    for eidx in files_list :
        fname = os.path.join(surf_folder, "tmp", eidx)
        mshu.surf2vtk(mesh,f"{fname}.surf",f"{fname}.vtk")
    
def picking_apex(segmentation,mesh,surf_folder,seg_tags):
    tags_list_lv = extract_tags(seg_tags,["LV_BP"])
    tags_list_la = extract_tags(seg_tags,["LA_BP"])
    lv_cavity = str(tags_list_lv[0])
    base = str(tags_list_la[0])

    pts = f'{mesh}.pts'
    vtx = os.path.join(surf_folder,"tmp/myocardium.epi.vtx")

    runner = CommandRunner()
    runner.set_log_dir(os.path.join(surf_folder, 'logs'))

    cmd = f"pickapex {segmentation} {lv_cavity} {base} {pts} {vtx} > {surf_folder}/myocardium.apex.vtx"
    runner.run(cmd, [f'{surf_folder}/myocardium.apex.vtx'])
    # veirfy work before removing this line
    # os.system(f"pickapex {segmentation} {lv_cavity} {base} {pts} {vtx} > {surf_folder}/myocardium.apex.vtx")

def meshtool_extract_biv(mesh,surf_folder,input_tags):
    tags_list_lv_string = get_tags_from_setup(input_tags, ["LV"])
    tags_list_rv_string = get_tags_from_setup(input_tags, ["RV"])

    extract_mesh_wrapper(mesh, os.path.join(surf_folder,"BiV/BiV"), f"{tags_list_lv_string},{tags_list_rv_string}")

def meshtool_map_vtx(surf_folder):
    ext_list = ["base.surf", "epi.surf", "lvendo.surf", "rvendo.surf", "rvendo_nosept.surf", "rvsept.surf"]
    # files_list = [os.path.join(surf_folder,"myocardium.apex.vtx")] # myocardium.apex.vtx not needed anymore
    files_list = [os.path.join(surf_folder,"tmp", f"myocardium.{ext}.vtx") for ext in ext_list]
    map_wrapper(os.path.join(surf_folder,"BiV/BiV"), ",".join(files_list), os.path.join(surf_folder,"BiV"), to_print=True)

    files_list = [os.path.join(surf_folder,"tmp",f"myocardium.{ext}") for ext in ext_list]
    map_wrapper(os.path.join(surf_folder,"BiV/BiV"), ",".join(files_list), os.path.join(surf_folder,"BiV"))


def renaming_myo_files(surf_folder):
    list_of_extensions = [
        # "apex.vtx", # myocardium.apex.vtx not needed anymore
        "base.surf",  
        "epi.surf",  
        "lvendo.surf", 
        "rvendo.surf", 
        "rvendo_nosept.surf", 
        "rvsept.surf", 
    ]

    bcmd = BasicCommands()
    for ext in list_of_extensions:
        src_file = os.path.join(surf_folder, f"BiV/myocardium.{ext}")
        dst_file = os.path.join(surf_folder, f"BiV/BiV.{ext}")

        bcmd.mymv(src_file, dst_file)
        bcmd.mymv(f'{src_file}.vtx', f'{dst_file}.vtx')

def meshtool_extract_la_for_UVCs(mesh,surf_folder,input_tags):
    tags_list_la = extract_tags(input_tags,["LA"])
    tags_list_la_string = str(tags_list_la[0])
    extract_mesh_wrapper(mesh, f"{surf_folder}/la/la", f"{tags_list_la_string}")

def meshtool_map_atrial_vtx(surf_folder, atrium):
    if atrium not in ["la", "ra"]:
        logger.error("Atrium must be either la or ra.")
        raise ValueError("Atrium must be either 'la' or 'ra'.")
    
    atrium = atrium.lower() # Ensure lowercase
    logger.info(f"Mapping atrial surfaces for {atrium}...")

    ext_list = ["apex.vtx", "base.surf.vtx", "epi.vtx", "lvendo.vtx"]
    files_list = [f"{surf_folder}/tmp/{atrium}.{ext}" for ext in ext_list]

    out_folder = os.path.join(surf_folder,atrium)
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(surf_folder, 'logs'))

    mshtl.map(os.path.join(out_folder, atrium), ",".join(files_list), out_folder)
    mshtl.convert(os.path.join(out_folder, atrium), os.path.join(out_folder, atrium), ifmt='', ofmt='vtk_bin')

def meshtool_map_vtx_la(surf_folder):
    meshtool_map_atrial_vtx(surf_folder, "la")

def meshtool_map_vtx_ra(surf_folder):
    meshtool_map_atrial_vtx(surf_folder, "ra")

def meshtool_extract_ra_for_UVCs(mesh,surf_folder,input_tags):
    tags_list_ra = extract_tags(input_tags,["RA"])
    tags_list_ra_string = str(tags_list_ra[0])
    extract_mesh_wrapper(mesh, f"{surf_folder}/ra/ra", f"{tags_list_ra_string}")

def meshtool_extract_peri(mesh,presimFolder,input_tags):

    tags_list_peri_string = get_tags_from_setup(input_tags, ["LV","RV","LA","RA","BB","AV_plane"])
    tags_list_not_peri_string = get_tags_from_setup(input_tags, ["Ao","PArt",
                                                  "MV","TV","AV","PV",
                                                  "LSPV","LIPV","RSPV","RIPV",
                                                  "LAA","SVC","IVC",
                                                  "LAA_ring","SVC_ring","IVC_ring",
                                                  "LSPV_ring","LIPV_ring","RSPV_ring","RIPV_ring", "FEC"])
    
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(presimFolder, 'logs'))

    peri_name = os.path.join(presimFolder, 'peri_surface')

    mshtl.extract_surface(mesh, peri_name, ofmt='vtk', op_tag_base=f"{tags_list_peri_string}-{tags_list_not_peri_string}")
    mshtl.extract_unreachable(f"{peri_name}.surfmesh", f"{peri_name}_CC", ofmt='carp_txt', ifmt='vtk')

    tmp_files = os.listdir(presimFolder)
    peri_surface_CC = []
    i = 0
    isfile=True
    while isfile:
        part_name = f'peri_surface_CC.part{i}'
        if f"{part_name}.elem" in tmp_files:
            peri_surface_CC.append(part_name)
        else: 
            isfile = False
        i += 1

    logger.info("Checking connected component size and keeping only biggest...")
    if len(peri_surface_CC)>1:
        CC_size = np.zeros((len(peri_surface_CC),),dtype=int)
        for i,CC in enumerate(peri_surface_CC):
            surf = read_elem(os.path.join(presimFolder, f'{CC}.elem'), el_type="Tr", tags=False)
            # surf = read_elem(presimFolder+CC+".elem",el_type="Tr",tags=False)
            CC_size[i] = surf.shape[0]

        peri_surface_CC_old = copy.deepcopy(peri_surface_CC)
        sorted_size = np.argsort(CC_size)
        peri_surface_CC[0] = peri_surface_CC_old[sorted_size[-1]]

        bcmd = BasicCommands()

        for i in range(len(peri_surface_CC)-1):
            logger.info("Removing extraneous surfaces...")
            bcmd.myrm(presimFolder+peri_surface_CC_old[sorted_size[i]]+".*")

        mshu.connected_component_to_surface(presimFolder+peri_surface_CC[0],
                               presimFolder+"/peri_surface.surf",
                               presimFolder+"/epicardium_for_sim")
    else:
        mshu.connected_component_to_surface(presimFolder+"peri_surface_CC.part0",
                               presimFolder+"/peri_surface.surf",
                               presimFolder+"/epicardium_for_sim")

def meshtool_extract_epi_endo_surfs(mesh,presimFolder,input_tags):
    outfolder = os.path.join(presimFolder, 'surfaces_simulation')
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(presimFolder, 'logs'))
    
    surface_out_name = os.path.join(outfolder, 'surface_heart')
    mshtl.extract_surface(mesh, surface_out_name, ofmt='carp_txt')
    mshtl.extract_unreachable(f"{surface_out_name}.surfmesh", f"{surface_out_name}_CC", ofmt='carp_txt', ifmt='')

    tmp_files = os.listdir(outfolder)
    surf_heart_CC = find_and_append(tmp_files, "surface_heart_CC")
    surf_heart_CC = keep_n_connected_components(surf_heart_CC, f"{presimFolder}/surfaces_simulation", keep_n=5)

    surfs = []
    pts = []
    surf_cogs = []

    for name in surf_heart_CC: 
        surf_ix = read_elem(f"{presimFolder}/surfaces_simulation/{name}.elem", el_type="Tr", tags=False)
        pts_ix = read_pts(f"{presimFolder}/surfaces_simulation/{name}.pts")

        surfs.append(surf_ix)
        pts.append(pts_ix)
        surf_cogs.append(mshu.find_cog_surf(pts_ix))
    
    logger.info("Finding the centre of gravity of each blood pool...")
    mesh_pts = read_pts(f"{mesh}.pts")
    mesh_elem = read_elem(f"{mesh}.elem",el_type="Tt",tags=True)

    surfaces_ids = []
    surf_orientated_out = False
    i = 0
    print(f'\n\n Number of surfs {len(surfs)}, pts {len(pts)}, surf_cogs {len(surf_cogs)}  ')
    while surf_orientated_out == False:
        print(f'\tAt index: {i}') 
        surf_orientated_out = mshu.query_outwards_surf(surfs[i],pts[i],surf_cogs[i])
        if surf_orientated_out == True:
            logger.info(f"      {surf_heart_CC[i]} is the epicardium")
            ID_epi = i
        i += 1
    remaining_surf_list = list(range(5))
    remaining_surf_list.remove(ID_epi)

    surfaces_ids.append((ID_epi,"epicardium"))

    tag_names = ["LV","RV","LA"] # "RA" is appended at the end 
    for tag in tag_names: 
        this_tag = extract_tags(input_tags,[tag])
        this_cog = mshu.find_cog_vol(mesh_pts,mesh_elem,this_tag[0])
        logger.info(f"      {tag} centre of gravity found.")
        
        surf_dist = []
        logger.info(f"Finding distance between surf CoGs and {tag} CoG...")
        for i in remaining_surf_list:
            dist = mshu.calculate_dist(surf_cogs[i],this_cog)
            surf_dist.append(dist)
        
        idx_ID = np.argmin(surf_dist)
        ID = remaining_surf_list[idx_ID]
        logger.info(f"      {surf_heart_CC[ID]} is the {tag} endocardium")
        remaining_surf_list.remove(ID)
        surfaces_ids.append((ID,f"{tag}_endo"))

    logger.info(f"And therefore...{remaining_surf_list[0]} is the RA endocardium")
    surfaces_ids.append((remaining_surf_list[0], "RA_endo"))
    
    opath = os.path.join(presimFolder,"surfaces_simulation")
    for surf_id, name in surfaces_ids:
        mshu.connected_component_to_surface(f"{opath}/{surf_heart_CC[surf_id]}", 
                                 f"{opath}/surface_heart.surf",
                                 f"{opath}/{name}")
        mshu.surf2vtk(mesh, f"{opath}/{name}.surf", f"{opath}/{name}.surf.vtk")

def intersect_surfaces(surf1,
                       surf2):

    surf1_view = surf1.view([('',surf1.dtype)]*surf1.shape[1])
    surf2_view = surf2.view([('',surf2.dtype)]*surf2.shape[1])

    common_view = np.intersect1d(surf1_view,surf2_view)

    common = np.array([list(row) for row in common_view])

    return common

def meshtool_extract_rings(mesh,presimFolder,input_tags):
    logger.info("Extracting the RSPV ring and RIPV ring for use as boundary conditions...")

    tags_list_rpv_rings_string = get_tags_from_setup(input_tags, ["RSPV_ring","RIPV_ring"])
    tags_list_other_string = get_tags_from_setup(input_tags,["LV","RV","LA","RA",
                                               "Ao","PArt",
                                               "MV","TV","AV","PV",
                                               "LSPV","LIPV","RSPV","RIPV",
                                               "LAA","SVC","IVC",
                                               "LAA_ring","SVC_ring","IVC_ring",
                                               "LSPV_ring","LIPV_ring", 
                                               "FEC","BB","AV_plane"])
    
    outfolder = os.path.join(presimFolder, 'surfaces_simulation', 'surfaces_rings')
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(presimFolder, 'logs'))
    mshtl.extract_surface(mesh, os.path.join(outfolder, 'RPVs_tmp'), ofmt='vtk', op_tag_base=f"{tags_list_rpv_rings_string}-{tags_list_other_string}")

    epicardium = read_elem(f"{presimFolder}/surfaces_simulation/epicardium.surf",el_type="Tr",tags=False,check_format=False)
    RPVs_tmp = read_elem(f"{outfolder}/RPVs_tmp.surf",el_type="Tr",tags=False,check_format=False)
    RPVs_surf = intersect_surfaces(RPVs_tmp,
                                   epicardium)
    write_surf_caroline(f"{outfolder}/RPVs.surf",RPVs_surf)
    mshu.surf2vtk(mesh,f"{outfolder}/RPVs.surf",f"{outfolder}/RPVs.vtk")

    logger.info("Extracting the SVC ring for use as a boundary condition...")
    tags_list_svc_ring_string = get_tags_from_setup(input_tags,["SVC_ring"])
    tags_list_other_string = get_tags_from_setup(input_tags,["LV","RV","LA","RA",
                                               "Ao","PArt",
                                               "MV","TV","AV","PV",
                                               "LSPV","LIPV","RSPV","RIPV",
                                               "LAA","SVC","IVC",
                                               "LAA_ring","IVC_ring",
                                               "LSPV_ring","LIPV_ring","RSPV_ring","RIPV_ring", 
                                               "FEC","BB","AV_plane"])
    
    mshtl.extract_surface(mesh, os.path.join(outfolder, 'SVC_tmp'), ofmt='vtk', op_tag_base=f"{tags_list_svc_ring_string}-{tags_list_other_string}")

    SVC_tmp = read_elem(f"{outfolder}/SVC_tmp.surf",el_type="Tr",tags=False,check_format=False)
    SVC_surf = intersect_surfaces(SVC_tmp,
                                  epicardium)    
    write_surf_caroline(f"{outfolder}/SVC.surf",SVC_surf)
    mshu.surf2vtk(mesh,f"{outfolder}/SVC.surf",f"{outfolder}/SVC.vtk")

    logger.info("Converting necessary surfs to vtx files...")
    rpvs_surface = np.loadtxt(f"{presimFolder}/surfaces_simulation/surfaces_rings/RPVs.surf",dtype=int,skiprows=1,usecols=[1,2,3])
    rpvs_vtx = mshu.surf2vtx(rpvs_surface)
    mshu.write_vtx(rpvs_vtx,f"{presimFolder}/surfaces_simulation/surfaces_rings/RPVs.surf.vtx")

    svc_surface = np.loadtxt(f"{presimFolder}/surfaces_simulation/surfaces_rings/RPVs.surf",dtype=int,skiprows=1,usecols=[1,2,3])
    svc_vtx = mshu.surf2vtx(svc_surface)
    mshu.write_vtx(svc_vtx,f"{presimFolder}/surfaces_simulation/surfaces_rings/SVC.surf.vtx")

def combine_elem_dats(heartFolder,presimFolder):
    la_map_dat=os.path.join(heartFolder, "surfaces_uvc_LA/la/uvc/map_rotational_z.dat")
    ra_map_dat=os.path.join(heartFolder, "surfaces_uvc_RA/ra/uvc/map_rotational_z.dat")

    bcmd = BasicCommands()

    bcmd.mycp(la_map_dat,os.path.join(presimFolder, "map_rotational_z_la.dat"))
    bcmd.mycp(ra_map_dat,os.path.join(presimFolder, "map_rotational_z_ra.dat"))

    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(presimFolder, 'logs'))

    msh_name = os.path.join(presimFolder, "myocardium_AV_FEC_BB")
    ATRIUM = lambda x: os.path.join(heartFolder, f"surfaces_uvc_{x.upper()}/{x}/{x}")
    DAT = lambda x: os.path.join(presimFolder, f"map_rotational_z_{x}")
    ODAT = lambda x: os.path.join(presimFolder, f"elem_dat_UVC_ek_inc_{x}")

    
    mshtl.interpolate_node2elem(ATRIUM('la'), f"{DAT('la')}.dat", f"{DAT('la')}_e.dat")
    mshtl.interpolate_node2elem(ATRIUM('ra'), f"{DAT('ra')}.dat", f"{DAT('ra')}_e.dat")

    mshtl.insert_data(msh_name, ATRIUM('la'), f"{DAT('la')}_e.dat", f"{ODAT('la')}.dat", mode='1')
    mshtl.insert_data(msh_name, ATRIUM('ra'), f"{DAT('ra')}_e.dat", f"{ODAT('ra')}.dat", mode='1')

    mshu.combine_rot_coords(presimFolder)
    elem_dat_name = "elem_dat_UVC_ek_combined"
    elem_dat_combined = os.path.join(presimFolder, elem_dat_name)
    
    carp_runner = CarpWrapper(heart_folder=heartFolder)
    carp_runner.set_log_dir(os.path.join(presimFolder, 'logs'))
    carp_runner.w_GlVTKConvert(msh_name, [], [f'{elem_dat_combined}.dat'], f'{msh_name}_{elem_dat_name}', trim_names=True, out_fmt='bin')

    # os.system("GlVTKConvert "
    #           +f"-m {presimFolder}/myocardium_AV_FEC_BB "
    #           +f"-e {presimFolder}/elem_dat_UVC_ek_combined.dat "
    #           +"-F bin "
    #           +f"-o {presimFolder}/myocardium_AV_FEC_BB_elem_dat_UVC_combined "
    #           +"--trim-names")

def convert(msh_path, ifmt, omsh, ofmt) : 
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(os.path.dirname(omsh), 'logs'))
    mshtl.convert(msh_path, omsh, ifmt, ofmt)

def convert_to_vtk(msh_path, omsh) : 
    convert(msh_path, 'carp_txt', omsh, "vtk")

def generate_fibres(msh, op, outmsh) : 
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(os.path.dirname(outmsh), 'logs'))
    mshtl.generate_fibres(msh, op, outmsh)

def insert_submesh(msh, submsh, outmsh, ofmt) : 
    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(os.path.dirname(outmsh), 'logs'))
    mshtl.insert_submesh(msh, submsh, outmsh, ofmt)
