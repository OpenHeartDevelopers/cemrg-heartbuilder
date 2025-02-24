from cemrg_heartbuilder.common.json_utils import json_to_init
from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

def main(args) : 
    print(args)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='Create submission files for simulation')
    parser.add_argument('--stimuli', type=str, help='Stimuli file')
    parser.add_argument('--tag_file', type=str, help='Tag file')
    parser.add_argument('--json_param_file', type=str, help='Json param file')
    parser.add_argument('--init_filename', type=str, help='Init filename')
    args = parser.parse_args()
    main(args)