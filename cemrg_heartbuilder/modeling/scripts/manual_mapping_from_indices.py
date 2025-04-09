import os 
import argparse 
import numpy as np

from cemrg_heartbuilder.modeling.file_utils import read_pts

def get_parser(): 
    parser = argparse.ArgumentParser(description='To run: python3 create_san_from_indices.py [path_to_points]', usage=main.__doc__)
    parser.add_argument("--input-pts", "-input-pts", type=str, help="Path to the input points file")
    parser.add_argument("--manual-indices", "-manual-indices", type=str, help="Path to the manual indices file")
    parser.add_argument("--value-at-idx", "-value-at-idx", type=float, help="Value at the indices file", default=3.0)
    parser.add_argument("--output-name", "-output-name", type=str, help="Name of the output file (saved in the same directory as input-pts)")

    return parser

def main(args):
    """
    Create a SAN from indices
    USAGE:
    """

    pts = read_pts(args.input_pts)
    num_pts = pts.shape[0]
    manual_indices = np.loadtxt(args.manual_indices, dtype=int)

    san = np.zeros((num_pts, 1), dtype=float)
    san[manual_indices, 0] = args.value_at_idx
    san_name = os.path.join(os.path.dirname(args.input_pts), args.output_name + ".dat")

    np.savetxt(san_name, san, fmt='%.6f')


if __name__ == '__main__' :
    parser = get_parser()
    args = parser.parse_args()
    
    main(args)