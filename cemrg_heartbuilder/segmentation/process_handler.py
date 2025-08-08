import os
import glob
import numpy as np
import json

from cemrg_heartbuilder.common.config import configure_logging
from cemrg_heartbuilder.common.json_utils import save_json

from cemrg_heartbuilder.segmentation.FourChamberProcess import FourChamberInputArguments
from cemrg_heartbuilder.segmentation.ImageAnalysis import ImageAnalysis
import cemrg_heartbuilder.segmentation.cut_labels as cuts

logger = configure_logging(log_name=__name__)
# CONSTANTS
ZERO_LABEL = 0
USE_NEW_IMPLEMENTATION = True
VEIN_CHOICES = ['LSPV', 'LIPV', 'RSPV', 'RIPV', 'LAA']
CYLINDER_CHOICES = ['SVC', 'IVC', 'Ao', 'PArt']
SLICER_SIZES_MM = { 'SVC' : [25, 70], 'IVC' : [25, 70], 'Ao' : [70, 10], 'PArt' : [100, 10] }
SLICER_SIZES =    { 'SVC' : [10, 30], 'IVC' : [10, 30], 'Ao' : [30, 2], 'PArt' : [30, 2] }

def get_input_arguments(input_arguments, saving_parameter_files=True) :
    inputs = FourChamberInputArguments(save_files=saving_parameter_files)
    inputs.parse_input_arguments(input_arguments)
    inputs.update() # always needed after parsing

    fourch_object = inputs.get_fourch_object()
    fourch_object.save_seg_steps = getattr(input_arguments, 'debug', False)
    fourch_object.is_mri = getattr(input_arguments, 'is_mri', False)

    return inputs, fourch_object

def get_origin_and_spacing(path2points:str, segmentation_name = "seg_corrected.nrrd", dicom_dir = 'ct', output_file = "") :
    """
    Find origin and spacing of the file.
    Needs a segmentation for spacing and dicom for origin.
    
    path2points: path to the folder with points
    segmentation_name: name of the segmentation file (inside path2points)
    dicom_dir: name of the dicom folder (inside path2points)

    output_file: name of the output file (optional, saved inside path2points)
    """
    def get_vec_string(vec) :
        return f'{vec[0]} {vec[1]} {vec[2]}'
    
    logger.info("Finding origin and spacing")
    dir_name = os.path.join(path2points, dicom_dir)

    list_of_files = sorted(filter(os.path.isfile, glob.glob(os.path.join(dir_name, '*')) ) )
    image_origin = ImageAnalysis.get_origin_from_dicom(list_of_files)

    origin_string = get_vec_string(image_origin)
    logger.info(f"Origin: {origin_string}")
    
    seg_nrrd = os.path.join(path2points, segmentation_name)
    image_spacing = ImageAnalysis.get_image_spacing(seg_nrrd)

    spacing_string = get_vec_string(image_spacing)    
    logger.info(f"Spacing: {spacing_string}")

    if output_file != "" :    
        logger.info(f"Saving origin and spacing to {path2points}/{output_file}")

        # adding _labels to the name of the file
        output_file_labels = output_file.split('.')[0] + '_labels.txt'
        output_path = os.path.join(path2points, output_file)
        with open(output_path, 'w') as f:
            f.write(f'{origin_string}\n')
            f.write(f'{spacing_string}\n')
        
        output_path_labels = os.path.join(path2points, output_file_labels)
        with open(output_path_labels, 'w') as f:
            f.write(f'origin\n')
            f.write(f'spacing\n')

def extract_origin_and_spacing(input_arguments) : 
    logger.info("Extracting origin and spacing")
    path2points = input_arguments.path_to_points
    input_image_name = input_arguments.seg_name

    input_name = os.path.join(path2points, input_image_name)

    ima = ImageAnalysis(path2points)
    im = ima.load_sitk_image(input_name)
    origin, spacing = ima.extract_origin_and_spacing(im)

    try :
        if input_arguments.print: 
            logger.info(f'Origin: {origin}')
            logger.info(f'Spacing: {spacing}')
            return
    except AttributeError:
        pass

    output_file = os.path.join(path2points, 'geometry.json')
    save_json({'origin': origin, 'spacing': spacing}, output_file)


def pad_image(input_arguments) :
    inputs, fcp = get_input_arguments(input_arguments)
    fcp.is_mri = input_arguments.is_mri
    fcp.debug = input_arguments.debug

    seg_name = input_arguments.seg_name
    output_name = input_arguments.output_name if input_arguments.output_name != '' else seg_name
    pad_size = input_arguments.pad_size

    logger.info(f"Padding image {seg_name} by {pad_size}")

    fcp.save_img_backup(seg_name) 
    seg_array = fcp.load_image_array(seg_name)
    
    fcp.save_origin_spacing(f'{inputs.path2originjson}.bak', True) # overwrite the origin and spacing
    padded_array = fcp.pad_image(seg_array, pad_size)
    
    fcp.save_origin_spacing(inputs.path2originjson, True) # overwrite the origin and spacing
    fcp.save_image_array(padded_array, output_name)

    logger.warning("Origin and spacing have been fixed. Re-select your points!")

def create_extra_veins(input_arguments) :
    _, fcp = get_input_arguments(input_arguments, saving_parameter_files=False)
    fcp.is_mri = True

    path2veinpoints = os.path.join(input_arguments.path_to_points, input_arguments.veins_file)
    with open(path2veinpoints, 'r') as f:
        points_data = json.load(f)

    seg_name = input_arguments.seg_name
    which_vein = input_arguments.which_vein
    slicer_radius = input_arguments.slicer_radius
    slicer_height = input_arguments.slicer_height    

    if which_vein not in VEIN_CHOICES :
        logger.error(f"Vein choice {which_vein} not in {VEIN_CHOICES}")
        raise ValueError(f"Vein choice {which_vein} not in {VEIN_CHOICES}")
        return
    
    pts1 = points_data[f'{which_vein}_1']
    pts2 = points_data[f'{which_vein}_2']
    pts3 = points_data[f'{which_vein}_3']
    points = np.row_stack((pts1,pts2,pts3))

    plane_name = f'{which_vein}.nrrd'
    fcp.cylinder(seg_name, points, fcp.DIR(plane_name), slicer_radius, slicer_height) 

def add_extra_veins_to_seg(input_arguments) :
    logger.info("Adding extra veins to the segmentation")
    inputs, fcp = get_input_arguments(input_arguments)
    fcp.is_mri = input_arguments.is_mri

    C = inputs.get_params_object()
    path2points, _, _ = inputs.get_file_paths()

    ima = ImageAnalysis(path2points)

    vein_dic = {
        'LSPV': C.LPV1_label,
        'LIPV': C.LPV2_label,
        'RSPV': C.RPV1_label,
        'RIPV': C.RPV2_label,
        'LAA' : C.LAA_label
    }

    which_vein = input_arguments.which_vein
    seg_name = input_arguments.seg_name

    if which_vein not in VEIN_CHOICES :
        logger.error(f"Vein choice {which_vein} not in {VEIN_CHOICES}")
        raise ValueError(f"Vein choice {which_vein} not in {VEIN_CHOICES}")
        return
    
    seg_array = fcp.load_image_array(seg_name)
    vein_array = fcp.load_image_array(f'{which_vein}.nrrd')

    logger.info(f"Adding {which_vein} to the segmentation")
    seg_corrected_array = ima.add_masks(seg_array, vein_array, ZERO_LABEL, vein_dic[which_vein])

    # save
    if fcp.is_mri : 
        fcp.ref_image(seg_array)
    
    fcp.save_image_array(seg_corrected_array, fcp.DIR(seg_name))

def create_cylinders_general(input_arguments) :
    which_cylinders = []
    if input_arguments.SVC:
        which_cylinders.append("SVC")
    if input_arguments.IVC:
        which_cylinders.append("IVC")
    if input_arguments.Ao:
        which_cylinders.append("Ao")
    if input_arguments.PArt:
        which_cylinders.append("PArt")
    
    if which_cylinders == []:
        logger.error("No cylinders selected. Exiting...") 
        return
    
    inputs, fcp = get_input_arguments(input_arguments, saving_parameter_files=False)
    fcp.ref_image_mri = fcp.load_image_as_sitk('seg_corrected.nrrd') if fcp.is_mri else None
    points_data = inputs.get_points_data()

    segmentation_name = input_arguments.seg_name

    if input_arguments.physical_points :
        points_data = fcp.convert_points_to_physical(points_data)
        
    if segmentation_name.endswith('.nii'):
        logger.info(f"Converting {segmentation_name} to .nrrd")
        segmentation_name = segmentation_name.replace('.nii','.nrrd')

    if not fcp.check_nrrd(segmentation_name) :
        msg = f"Could not find {segmentation_name} file and conversion to .nii failed."
        logger.error(msg)
        raise FileNotFoundError(msg)
    
    slicer_dict = SLICER_SIZES_MM if input_arguments.mm  else SLICER_SIZES
    for name in which_cylinders :
        if name not in CYLINDER_CHOICES :
            logger.error(f"Cylinder choice {name} not in {CYLINDER_CHOICES}, continuing with the next one...")
            continue

        radius, height = slicer_dict[name]
        points = np.row_stack((points_data[f'{name}_1'], points_data[f'{name}_2'], points_data[f'{name}_3']))
        logger.info(f"Generating cylinder: {name}\n Radius: {radius}, Height: {height}")

        if input_arguments.mm :
            fcp.cylinder_in_mm(segmentation_name, points, fcp.DIR(f'{name}.nrrd'), radius, height)
        else : 
            fcp.cylinder(segmentation_name, points, fcp.DIR(f'{name}.nrrd'), radius, height)

def create_svc_ivc(input_arguments) :
    _, fcp = get_input_arguments(input_arguments)
    segmentation_name = input_arguments.seg_name
    output_segname = "seg_s2a.nrrd"

    if segmentation_name.endswith('.nii'):
        logger.info(f"Converting {segmentation_name} to .nrrd")
        segmentation_name = segmentation_name.replace('.nii','.nrrd')
   
    if not fcp.check_nrrd(segmentation_name) : 
        msg = f"Could not find {segmentation_name} file and conversion to .nii failed."
        logger.error(msg)
        raise FileNotFoundError(msg)
    
    fcp.ref_image_mri = fcp.load_image_as_sitk('seg_corrected.nrrd') if fcp.is_mri else None
    fcp.create_and_save_svc_ivc(segmentation_name, "SVC.nrrd", "IVC.nrrd", output_segname)

def cut_vessels(input_arguments) :
    logger.info("Cutting vessels")
    inputs, _ = get_input_arguments(input_arguments)

    path2points, _, _ = inputs.get_file_paths()
    C = inputs.get_params_object() # CONSTANTS
    seg_name = input_arguments.seg_name 

    basename = seg_name.split(".")[0]

    input_seg = os.path.join(path2points, seg_name)
    output_seg = os.path.join(path2points, f"{basename}_aorta.nrrd")
    cuts.cut_vessels(input_seg, C.Ao_BP_label, C.LV_BP_label, C.Aorta_bp_cutoff, output_seg)

    input_seg = output_seg
    output_seg = os.path.join(path2points, f"{basename}_PA.nrrd")
    cuts.cut_vessels(input_seg, C.PArt_BP_label, C.RV_BP_label, C.PArt_bp_cutoff, output_seg)

    input_seg = output_seg
    output_seg = os.path.join(path2points, f"{basename}_SVC.nrrd")
    cuts.reassign_vessels(input_seg, C.SVC_label, C.RA_BP_label, C.SVC_bp_cutoff, output_seg)

    input_seg = output_seg
    output_seg = os.path.join(path2points, "seg_s2f.nrrd")
    cuts.reassign_vessels(input_seg, C.IVC_label, C.RA_BP_label, C.IVC_bp_cutoff, output_seg)

def create_myocardium_refact(input_arguments) :
    logger.info("Creating myocardium")
    _, fcp = get_input_arguments(input_arguments)
    fcp.is_mri = input_arguments.is_mri
    fcp.swap_axes = True
    fcp.debug = input_arguments.debug
    fcp.ref_image_mri = fcp.load_image_as_sitk('seg_corrected.nrrd') if fcp.is_mri else None

    # fcp.CONSTANTS.load_vein_cutoff(inputs)
    C=fcp.CONSTANTS

    input_seg_array = fcp.load_image_array('seg_s2f.nrrd')
    logger.info("<Step 1/10> Creating myocardium for the LV outflow tract")
    seg_new_array = fcp.myo_lv_outflow_tract(input_seg_array, 'seg_s3a.nrrd')

    logger.info("<Step 2/10> Creating the aortic wall")
    seg_new_array, ao_distmap = fcp.myo_aortic_wall(seg_new_array, 'seg_s3b.nrrd')
    
    logger.info(f'Aorta open cutoff: {C.Aorta_open_cutoff}')
    seg_new_array = fcp.myo_helper_open_artery(seg_new_array, cut_ratio=C.Aorta_open_cutoff, basename='seg_s3b', suffix='aorta')

    logger.info("<Step 3/10> Creating the pulmonary artery wall")
    seg_new_array = fcp.myo_pulmonary_artery(seg_new_array, 'seg_s3c.nrrd')

    logger.info(f'PArt open cutoff: {C.PArt_open_cutoff}')
    seg_new_array = fcp.myo_helper_open_artery(seg_new_array, cut_ratio=C.PArt_open_cutoff, basename='seg_s3c', suffix='PA')

    logger.info("<Step 5/10> Creating the right ventricular myocardium")
    seg_new_array = fcp.myo_right_ventricle(seg_new_array, 'seg_s3g.nrrd')

    logger.info("<Step 6/10> Creating the left atrial myocardium")
    seg_new_array = fcp.myo_left_atrium(seg_new_array, 'seg_s3h.nrrd')

    logger.info("<Step 7/10> Creating the right atrial myocardium")
    seg_new_array, ra_myo_array = fcp.myo_right_atrium(seg_new_array, 'seg_s3i.nrrd')
    seg_new_array = fcp.myo_push_in_ra(seg_new_array, ra_myo_array, ao_distmap)

    logger.info("<Step 8/10> LA myo: Pushing the left atrium with the aorta")
    seg_new_array = fcp.myo_push_in_la(seg_new_array)

    logger.info("<Step 9/10> PArt wall: Pushing the pulmonary artery with the aorta")
    seg_new_array = fcp.myo_push_in_part(seg_new_array)

    logger.info("<Step 10/10> RV myo: Pushing the right ventricle with the aorta")
    seg_new_array = fcp.myo_push_in_rv(seg_new_array)

    fcp.save_image_array(seg_new_array, fcp.DIR('seg_s3p.nrrd'))

def create_valve_planes_refact(input_arguments) :
    logger.info("Creating valve planes")    
    _, fcp = get_input_arguments(input_arguments)
    fcp.debug = input_arguments.debug
    fcp.swap_axes = True
    fcp.is_mri = input_arguments.is_mri
    fcp.ref_image_mri = fcp.load_image_array('seg_s2a.nrrd') if fcp.is_mri else None

    input_seg_array = fcp.load_image_array('seg_s3p.nrrd')
    
    logger.info("<Step 2/8> Creating the mitral valve")
    seg_new_array, la_bp_thresh, lv_myo_distmap = fcp.valves_mitral_valve(input_seg_array)

    logger.info("<Step 3/8> Creating the tricuspid valve")
    seg_new_array, ra_bp_distmap, rv_myo_distmap = fcp.valves_tricuspid_valve(seg_new_array)
    
    logger.info("<Step 4/8> Creating the aortic valve")
    seg_new_array, lv_myo_distmap = fcp.valves_aortic_valve(seg_new_array, lv_myo_distmap)

    logger.info("<Step 5/8> Creating the pulmonary valve")
    seg_new_array = fcp.valves_pulmonary_valve(seg_new_array, rv_myo_distmap)
    seg_h_array = seg_new_array

    logger.info("<Step 6/8> Create the distance maps needed to cut the vein rings")
    la_myo_thresh, ra_myo_thresh = fcp.valves_vein_rings_dmaps(seg_new_array)

    logger.info("<Step 7/8> Cutting the vein rings")
    seg_new_array, seg_i_array = fcp.valves_vein_rings(seg_new_array, seg_h_array, la_myo_thresh, ra_myo_thresh)
    fcp.save_if_seg_steps(seg_new_array, 'seg_s4j.nrrd')

    logger.info("<Step 8/8> Creating the valve planes")
    seg_new_array = fcp.valves_planes(seg_new_array, la_bp_thresh, ra_bp_distmap) 
    fcp.save_image_array(seg_new_array, fcp.DIR('seg_s4k.nrrd'))

    logger.info("Valve planes created")
    
def clean_segmentation_refact(input_arguments) :  
    logger.info("Cleaning segmentation")
    _, fcp = get_input_arguments(input_arguments)
    fcp.debug = input_arguments.debug

    C=fcp.CONSTANTS

    input_image = 'seg_s4k.nrrd'
    output_image = 'seg_s5.nrrd'

    list_of_corrections1 = [(C.RPV1_ring_label,C.RPV2_ring_label,C.RPV2_label,C.ring_thickness),
                            (C.LPV1_ring_label,C.LPV2_ring_label,C.LPV2_label,C.ring_thickness),
                            (C.LPV1_ring_label,C.LAA_ring_label,C.LAA_label,C.ring_thickness),
                            (C.RV_myo_label,C.Ao_wall_label,C.Ao_BP_label,C.Ao_WT),
                            (C.SVC_ring_label,C.LA_myo_label,C.LA_BP_label,C.LA_WT)]
    
    seg_new_array = fcp.load_image_array(input_image)

    
    for pusher_wall_lab,pushed_wall_lab,pushed_BP_lab, pushed_WT in list_of_corrections1 : 
        seg_new_array = fcp.pushing_in(seg_new_array, pusher_wall_lab, pushed_wall_lab, pushed_BP_lab, pushed_WT)
        logger.info(f'Shape after pushing in {pusher_wall_lab} to {pushed_wall_lab}: {seg_new_array.shape}')

    
    labels=[C.RV_BP_label, C.PArt_WT, C.PArt_wall_label, C.RV_myo_label, C.RV_myo_label]
    seg_new_array, _, _, _ = fcp.extract_structure(seg_new_array, labels, "RV_myo_DistMap", "RV_myo_extra.nrrd", "seg_s5.nrrd")

    fcp.save_image_array(seg_new_array, fcp.DIR(output_image))



