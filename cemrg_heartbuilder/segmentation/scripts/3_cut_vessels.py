import argparse

from cemrg_heartbuilder.segmentation.process_handler import cut_vessels

def main(args):
    """
    Cut vessels from points
    USAGE:
        python3 cut_vessels.py [path_to_points] [--seg-name [seg_name]] [OPTIONS]

    ARGUMENTS:
        path_to_points: Path to the folder containing the points
        seg_name: Name of the segmentation file (default: seg_s2a.nrrd)

        --modify-label [key1=value1 key2=value2 ...] Modify label in the format key=value


    OPTIONAL ARGUMENTS:
        --labels-file [labels_file]
        --thickness-file [thickness_file]
        --vein-cutoff-file [vein_cutoff_file]
    """

    cut_vessels(args)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='To run: python3 cut_vessels.py [path_to_points]')
    parser.add_argument("path_to_points")
    parser.add_argument("--seg-name", "-seg-name", type=str, default="seg_s2a.nrrd") 
    parser.add_argument('--origin-spacing-json', '-origin-spacing-json', type=str, required=True, help='Path to the json file containing the origin and spacing of the image')
    
    files_group = parser.add_argument_group('files_group', 'File names')
    files_group.add_argument("--labels-file", "-labels-file", type=str, required=False, default=None, help="Name of the json file containing custom labels")
    files_group.add_argument("--thickness-file", "-thickness-file", type=str, required=False, default=None, help="Name of the json file containing custom thickness")
    files_group.add_argument("--vein-cutoff-file", "-vein-cutoff-file", type=str, default=None, help="Name of the json file containing vein cutoff")

    optional_group = parser.add_argument_group('optional_group', 'Optional arguments')
    optional_group.add_argument("--modify-label", "-modify-label", nargs='*', help="Modify label in the format key=value, e.g., --modify-label SVC_label=5 IVC_label=6 RA_BP_label=10")

    args = parser.parse_args()
    main(args)
