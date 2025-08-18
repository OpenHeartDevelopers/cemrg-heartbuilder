#!/usr/bin/env python3
import sys
import argparse
import os
import shutil 
from pathlib import Path

import numpy as np
import SimpleITK as sitk
import nrrd

from cemrg_heartbuilder.common.config import configure_logging 
logger = configure_logging(__name__)

def get_parser():
    argparse.ArgumentParser(description="Convert NRRD files between canonical and reference space.") 
    parser.add_argument('mode', choices=['canonical', 'reference'], help="Mode of conversion: 'canonical' or 'reference'.")
    parser.add_argument("--input", '-in', type=str, help="Path to the NRRD file to convert.")
    parser.add_argument("--output", '-out', type=str, help="Path to save the converted NRRD file.")
    parser.add_argument('--reference', '-ref', type=str, help="Path to the reference NRRD file.")

    optionals = parser.add_argument_group('Optional Arguments')
    optionals.add_argument('--output-folder', '-output-folder', type=str, default=None, help="Folder to save the output file [output_folder/input_filename]. Overrides the output path if specified.")
    optionals.add_argument('--dry-run', '-dry-run', action='store_true', help="Perform a dry run without saving the output file.")  

    return parser
                           

EXTENSION = 'nrrd'
def add_suffix(filename, suffix) -> Path:
    if not isinstance(filename, Path):
        filename = Path(filename).expanduser()

    return filename.with_name(f"{filename.stem}_{suffix}{filename.suffix}")

def rm_suffix(filename, suffix) -> Path:
    if not isinstance(filename, Path):
        filename = Path(filename).expanduser()
        
    return filename.with_name(f"{filename.stem.replace(f'_{suffix}', '')}{filename.suffix}")
        

def get_filenames_for_canonical(input_path: str) -> list:
    if not isinstance(input_path, Path):
        input_path = Path(input_path).expanduser()
    
    output_canonical = add_suffix(input_path, 'canonical')
    output_reference = add_suffix(input_path, 'reference')
    
    return output_canonical, output_reference, input_path

def fix_header_to_axis_aligned(hdr):
    """Modify NRRD header to make space directions axis-aligned."""
    hdr = hdr.copy()
    dirs = np.asarray(hdr["space directions"], dtype=float)

    # Compute voxel sizes (norms of direction vectors)
    spacings = np.linalg.norm(dirs, axis=1)
    if np.any(spacings <= 0):
        raise ValueError(f"Invalid spacing values: {spacings}")

    # Replace space directions with a diagonal matrix
    aligned_dirs = np.diag(spacings)
    hdr["space directions"] = aligned_dirs

    # Update srow_* fields for ITK/NIfTI compatibility
    origin = hdr["space origin"]
    hdr["srow_x"] = f"{aligned_dirs[0,0]:.6f} 0.000000 0.000000 {origin[0]:.6f}"
    hdr["srow_y"] = f"0.000000 {aligned_dirs[1,1]:.6f} 0.000000 {origin[1]:.6f}"
    hdr["srow_z"] = f"0.000000 0.000000 {aligned_dirs[2,2]:.6f} {origin[2]:.6f}"

    return hdr

def save_fixed_nrrd(data, hdr_fixed, out_path):
    """Save the fixed NRRD data and header."""
    if not isinstance(out_path, Path):
        out_path = Path(out_path).expanduser()

    nrrd.write(str(out_path), data, hdr_fixed)

def convert_to_canonical_space(nrrd_path: str, output_path: str, dry_run: bool = False):
    nrrd_path = Path(nrrd_path).expanduser()
    
    if dry_run: 
        logger.info(f"DRY_RUN: {nrrd_path} -> {output_path}")  
        return
    
    if not nrrd_path.is_file():
        fnotfoundmsg = f"File not found: {nrrd_path}"
        logger.error(fnotfoundmsg)
        ValueError(fnotfoundmsg) 


    logger.info(f"Reading: {nrrd_path}")
    data, hdr = nrrd.read(nrrd_path)

    logger.info("Fixing header...")
    hdr_fixed = fix_header_to_axis_aligned(hdr)

    save_fixed_nrrd(data, hdr_fixed, output_path)
    logger.info(f"Saved canonical NRRD: {output_path}")

def convert_to_image_reference_space(img_path: str, reference_path: str, output_path: str, dry_run: bool = False):
    if dry_run:
        logger.info(f"DRY_RUN: {img_path} -> {reference_path} at {output_path}")
        return
    
    if not os.path.exists(img_path):
        raise FileNotFoundError(f"Image file not found: {img_path}")
    if not os.path.exists(reference_path):
        raise FileNotFoundError(f"Reference image file not found: {reference_path}")
    

    img = sitk.ReadImage(img_path)
    reference_img = sitk.ReadImage(reference_path)

    img.setDirection(reference_img.GetDirection())

    # Save the reoriented image
    sitk.WriteImage(img, output_path)

def prepare_output_folder(output_folder, input_file, mode):
    """Create the output folder and info.txt if needed."""
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
        logger.info(f"Created output folder: {output_folder}")
        
    info_filename = os.path.join(output_folder, 'info.txt')
    if os.path.exists(info_filename):
        logger.warning(f"Info file already exists: {info_filename}. It will be overwritten.")
    else:
        logger.info(f"Creating info file: {info_filename}")
    with open(info_filename, 'w') as f:
        f.write(f"Files saved here are converted into {mode} space.")
        f.write(f"\nInput file: {input_file}")
        f.write(f"\nOutput folder: {output_folder}")

def main(args):
    if args.output_folder is not None:
        prepare_output_folder(args.output_folder, args.input, args.mode)
        args.output = os.path.join(args.output_folder, os.path.basename(args.input)) 
    if args.mode == 'canonical':
        convert_to_canonical_space(args.input, args.output, args.dry_run)
    elif args.mode == 'reference':
        convert_to_image_reference_space(args.input, args.reference, args.output, args.dry_run)
    else:
        raise ValueError("Invalid mode. Use 'canonical' or 'reference'.")
    
    args.output = os.path.join(args.output_folder, os.path.basename(args.input)) 

    if args.mode == 'canonical':
        convert_to_canonical_space(args.input, args.output, args.dry_run)

    elif args.mode == 'reference':
        convert_to_image_reference_space(args.input, args.reference, args.output, args.dry_run)
    else:
        raise ValueError("Invalid mode. Use 'canonical' or 'reference'.")

if __name__ == "__main__":
    parser = get_parser()

    args = parser.parse_args()
    main(args)