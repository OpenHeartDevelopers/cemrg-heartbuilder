import os
import shutil
import argparse

from cemrg_heartbuilder.common.config import configure_logging

logger = configure_logging(__name__)

EXPECTED_FILES = {
    'sims_folder': [
        {
            'key': 'model_mesh',
            'src': ['myocardium_AV_FEC_BB_lvrv'],
            'rename': lambda f: f.replace('bin_', ''),
            'ext': ['belem', 'bpts', 'blon']
        },
        {
            'key': 'vtx_files',
            'src': ['fascicles_lv', 'fascicles_rv', 'SAN'],
            'ext': ['vtx']
        },
        {
            'key': 'surf_files',
            'src': ['epicardium_for_sim', 'LA_endo', 'LV_endo', 'RA_endo', 'RPVs', 'RV_endo', 'SVC'],
            'ext': ['surf']
        },
        {
            'key': 'dat_files',
            'src': ['pericardium_scale'],
            'ext': ['dat']
        }
    ],
    'parfiles': [
        {
            'src': ['tags_lvrv'],
            'ext': ['json']
        }
    ]
}

def copy_file(src, dst, dry_run=False):
    """Copy a file from src to dst, create directories if needed."""
    if dry_run:
        logger.info(f"Would copy: {src} -> {dst}")
        return
    
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        shutil.copy2(src, dst)
        logger.info(f"Copied: {src} -> {dst}")
    except FileNotFoundError:
        logger.warning(f"File not found: {src}")

def export_files(args):
    """Export selected files from heart_folder to output_folder."""

    heart_folder = args.heart_folder
    if not os.path.exists(heart_folder):
        logger.error(f"Folder '{heart_folder}' not found.")
        return

    output_folder = args.output_folder
    dry_run = args.dry_run

    logger.info(f"Exporting files from {heart_folder} to {output_folder}")
    os.makedirs(output_folder, exist_ok=True)

    for folder, file_list in EXPECTED_FILES.items():
        folder_path = os.path.join(heart_folder, folder)

        if not os.path.exists(folder_path):
            logger.error(f"Expected folder '{folder}' not found in {heart_folder}")
            continue

        for entry in file_list:
            src_info = entry['src']

            for ext in entry['ext']: 
                for file_base in src_info:
                    dst_base = entry['rename'](file_base) if 'rename' in entry else file_base
                    src_file = os.path.join(folder_path, f"{file_base}.{ext}")
                    dst_file = os.path.join(output_folder, f"{dst_base}.{ext}")

                    copy_file(src_file, dst_file, dry_run)

    logger.info("Export completed.")

    scp_cmd = f'scp -r {output_folder} username@remote_host:/PATH/TO/FOLDER/'
    msg = f"To copy this folder to an external server, use the following command:\n\n\t{scp_cmd}\n\n"
    msg += "DO NOT forget the final foward slash in the remote path!"
    logger.info(msg)


# ========== CLI Parser ==========
def get_parser():
    parser = argparse.ArgumentParser(description='Export complete heart model to a folder.')
    parser.add_argument('-heart-folder', '--heart-folder', type=str, required=True, help='Path to the folder containing the heart model data.')
    parser.add_argument('-output-folder', '--output-folder', type=str, required=True, help='Path to the folder where the exported model will be saved.')
    parser.add_argument('-dry-run', '--dry-run', action='store_true', help='Perform a dry run without copying files.')
    return parser

# ========== Main Entry Point ==========
def main(args):
    export_files(args)

if __name__ == '__main__':
    parser = get_parser()
    
    args = parser.parse_args()
    main(args)
