import numpy as np 
import os

from cemrg_heartbuilder.modeling.file_utils import read_pts, write_vtx, read_vtx 
from cemrg_heartbuilder.modeling.motion_volume import write_pts 
from cemrg_heartbuilder.common.json_utils import load_json
from cemrg_heartbuilder.modeling.mesh_utils import extract_tags
from cemrg_heartbuilder.common.MeshtoolWrapper import MeshtoolWrapper
from cemrg_heartbuilder.common.ioutils import BasicCommands

from cemrg_heartbuilder.common.config import configure_logging, DEFAULT_LOG_DIR
logger = configure_logging(log_name=__name__)

CHOICES_CHAMBER = ["LA", "RA"]
CHAMBER_BIV_UVC = {"LA": -1, "RA": 1}
CHAMBER_VALVE = {"LA": "MV", "RA": "TV"}
def compute_rotation_matrix(heartFolder, chamber, input_tags,biv_pts,biv_uvc_z,biv_uvc_v, msh_subpath="meshing/myocardium_OUT/myocardium"):
    ## Reorient the mesh such that the Z coordinate of the apex is 0 and the base is 1

    if chamber not in CHOICES_CHAMBER:
        msg = f"Chamber {chamber} not in {CHOICES_CHAMBER}"
        logger.error(msg)
        raise ValueError(msg)

    logger.info('Find LV apex')
    condition = (biv_uvc_v == CHAMBER_BIV_UVC[chamber])
    relevant_uvc_z = biv_uvc_z[condition]

    apex_index_biv = np.argmin(relevant_uvc_z)
    apex_pts = biv_pts[condition][apex_index_biv]

    logger.info('Find valve centre')
    valve = CHAMBER_VALVE[chamber]
    tags_list_valve = extract_tags(input_tags,[valve])
    valve_name = f'{heartFolder}/surfaces_uvc/tmp/{valve}'

    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(heartFolder, 'surfaces_uvc/tmp', 'logs'))
    mshtl.extract_mesh(f'{heartFolder}/{msh_subpath}', f'-tags={tags_list_valve[0]}', valve_name, 'carp_txt')

    valve_pts = read_pts(f'{valve_name}.pts')
    valve_centre_pts = np.mean(valve_pts, axis=0)
    
    logger.info('Calculate the vector from apex to base')
    vector_apba = valve_centre_pts - apex_pts
    rotation_angle = np.arctan2(vector_apba[2], vector_apba[1])
    c_Th = np.cos(rotation_angle)
    s_Th = np.sin(rotation_angle)
    rotation_matrix = np.array([[   0,     0, 1],
                                [c_Th, -s_Th, 0],
                                [s_Th,  c_Th, 0] ])

    return rotation_matrix, valve_centre_pts

def rotate_mesh(mesh_pts, rotation_matrix, fixed_point):
    mesh_pts_rotated = np.dot(rotation_matrix, (mesh_pts - fixed_point).T).T + fixed_point

    return mesh_pts_rotated

def find_apex(heartFolder,input_tags,chamber,biv_pts,biv_uvc_z,biv_uvc_v, msh_subpath="meshing/myocardium_OUT/myocardium"):
    if chamber not in CHOICES_CHAMBER:
        msg = f"Chamber {chamber} not in {CHOICES_CHAMBER}"
        logger.error(msg)
        raise ValueError(msg)
    
    chamber_pts_name = f"{heartFolder}/surfaces_uvc_{chamber}/{chamber.lower()}/{chamber.lower()}"
    atrium_pts = read_pts(f"{chamber_pts_name}.pts")

    rotation_matrix, valve_centre_pts = compute_rotation_matrix(heartFolder=heartFolder, chamber=chamber, input_tags=input_tags,biv_pts=biv_pts,biv_uvc_z=biv_uvc_z,biv_uvc_v=biv_uvc_v, msh_subpath=msh_subpath)
    atrium_pts_rotated = rotate_mesh(mesh_pts=atrium_pts, rotation_matrix=rotation_matrix, fixed_point=valve_centre_pts)
    atrium_apex_idx = np.argmax(atrium_pts_rotated[:,2])

    write_vtx(vtx=np.asarray([atrium_apex_idx]), filename=f"{chamber_pts_name}.lvapex.vtx")

    return atrium_pts

def find_closest_idx(array, target_point):
    distances = np.linalg.norm(array - target_point, axis=1)
    closest_index = np.argmin(distances)

    return closest_index

def select_landmarks(heartFolder, input_tags, msh_subpath="meshing/myocardium_OUT/myocardium"):

    # Common files used by both LA and RA
    biv_pts = read_pts(f"{heartFolder}/surfaces_uvc/BiV/BiV.pts")
    biv_uvc_z = np.genfromtxt(f"{heartFolder}/surfaces_uvc/BiV/uvc/BiV.uvc_z.dat")
    biv_uvc_v = np.genfromtxt(f"{heartFolder}/surfaces_uvc/BiV/uvc/BiV.uvc_ven.dat")
    input_tags = load_json(input_tags)

    LA_pts = find_apex(heartFolder,input_tags,"LA",biv_pts,biv_uvc_z,biv_uvc_v, msh_subpath=msh_subpath)
    RA_pts = find_apex(heartFolder,input_tags,"RA",biv_pts,biv_uvc_z,biv_uvc_v, msh_subpath=msh_subpath)

    msh_tmp_dir = f'{heartFolder}/meshing/myocardium_OUT/tmp'

    logger.info('Extract the atrial septum and find the central point')
    bcmd = BasicCommands()
    bcmd.mymkdir(f"{msh_tmp_dir}")
    
    tags_list_atria = extract_tags(input_tags,["LA","RA"])
    tags_atria_str = ':'.join([str(t) for t in tags_list_atria])

    mshtl = MeshtoolWrapper()
    mshtl.set_log_dir(os.path.join(heartFolder, 'meshing/myocardium_OUT/tmp', 'logs'))
    mshtl.extract_surface(f'{heartFolder}/{msh_subpath}', f'{msh_tmp_dir}/atrial_septum', 'carp_txt', tags_atria_str)

    atrial_septum_pts = read_pts(f"{msh_tmp_dir}/atrial_septum.surfmesh.pts")
    atrial_septum_centre_pts = np.mean(atrial_septum_pts, axis=0)

    # To make sure we are in the surface
    atrial_septum_centre_idx =  find_closest_idx(atrial_septum_pts, atrial_septum_centre_pts)
    atrial_septum_centre_pts = atrial_septum_pts[atrial_septum_centre_idx]

    logger.info('Find the closest idx in the la and ra to the centre point')
    LA_septum_idx = find_closest_idx(LA_pts, atrial_septum_centre_pts)
    write_vtx(vtx=np.asarray([LA_septum_idx]), filename=f"{heartFolder}/surfaces_uvc_LA/la/la.rvsept_pt.vtx")
    logger.info(f'LA septum ID: {LA_septum_idx}')

    RA_septum_idx = find_closest_idx(RA_pts, atrial_septum_centre_pts)
    write_vtx(vtx=np.asarray([RA_septum_idx]), filename=f"{heartFolder}/surfaces_uvc_RA/ra/ra.rvsept_pt.vtx")
    logger.info(f'RA septum ID: {RA_septum_idx}')
