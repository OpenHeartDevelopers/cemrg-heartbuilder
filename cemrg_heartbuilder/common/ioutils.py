import os
import json 
import platform 
import logging 
import numpy as np 
import vtk
from vtk.util import numpy_support
import shutil 

from itertools import islice

from cemrg_heartbuilder.common.config import configure_logging, DEFAULT_LOG_DIR
from cemrg_heartbuilder.common.CommandRunner import CommandRunner
milog = configure_logging(log_name='ioutils')

def txt2json(points_txt, labels_txt, output_json):
	points = np.loadtxt(points_txt)

	with open(labels_txt,"r") as labels:
		L=labels.read().splitlines()		# removes the /n from each line

	my_dict=dict(zip(L,range(len(L))))		# creates a dict of the right size with the labels

	for i in range(len(L)):
		my_dict[L[i]] = points[i].tolist()		# populates dict with points

	json_object = json.dumps(my_dict, indent = 4)

	with open(output_json, "w") as outfile:
		outfile.write(json_object)
				
def smart_join(path1, path2):
	common_prefix = os.path.commonprefix([path1, path2])
	remaining_path = os.path.relpath(path2, common_prefix)
	
	res_path = os.path.join(common_prefix, remaining_path)
	
	return res_path
def parse_txt_to_json(path2points, path2file, pts_name, labels_name, out_name=""): 
	if out_name == "":
		out_name = pts_name
	if path2file == "":
		points_file = smart_join(path2points,f'{pts_name}.txt')
		labels_file = smart_join(path2points, f'f{labels_name}.txt')
		output_file = smart_join(path2points, f'{out_name}.json')
		txt2json(points_file, labels_file, output_file)
	else:
		output_file = smart_join(path2points, path2file)
	
	return output_file

def get_json_data(path2file):
	fname = os.path.basename(path2file)
	milog.info(f"Reading {fname} file...")
	if not os.path.exists(path2file):
		milog.info(f"ERROR: {fname} file does not exist. Please run txt_2_json.py first.")
		raise FileNotFoundError 
	
	with open(path2file) as file:
		data = json.load(file)
	
	return data

def copy_file_no_header(src, dst, skip_lines=1):
    with open(src, 'r') as infile, open(dst, 'w') as outfile:
        for line in islice(infile, skip_lines, None):
            outfile.write(line)

def find_file_in_folder(folder, filename) : 
    
    for root, dirs, files in os.walk(folder):
        if filename in files:
            return os.path.join(root, filename)
    return None


class BasicCommands(CommandRunner) :
    def __init__(self, debug=False, log_dir=DEFAULT_LOG_DIR):
        super().__init__(debug, log_dir, verbose=False)
        self.logger = configure_logging("BasicCommands", log_level=logging.INFO)
        # self.logger.info("Initialized BasicCommands")
		
    @staticmethod
    def mycp(self, src, dst) : 
        """
        Copy a file from source to destination. 
        """
        if platform.system() == "Windows" : 
            command = f"copy {src} {dst}"
        else :
            command = f"cp {src} {dst}"
        
        self.logger.info(f"Copying file from {src} to {dst}")
        self.run_command(command, expected_outputs=[dst])
		
    def mymkdir(self, path) : 
        """
        Create a directory at the given path. 
        """
        os.makedirs(path, exist_ok=True)
        if self._verbose :
            self.logger.info(f"Created directory at {path}")
	
    def myrm_dir(self, path) :
        """
		Remove a directory at the given path.
		"""
        shutil.rmtree(path)
        if self._verbose :
            self.logger.info(f"Removed directory at {path}")
							
    def myrm(self, path) :
        """
		Remove a file at the given path. 
		"""
        if '*' in path : 
            cmd = f"rm {path}"
            self.run_command(cmd)
        else :
            os.remove(path)
        
        if self._verbose :
            self.logger.info(f"Removed file at {path}")

    def mymv_dir(self, src, dst) :
        """
        Move a directory from source to destination.
        """
        shutil.move(src, dst)
        if self._verbose :
            self.logger.info(f"Moved directory from {src} to {dst}")
	
    def mymv(self, src, dst) :
        """ 
		Move a file from source to destination.	
		"""
        os.rename(src, dst)
        # if platform.system() == "Windows" : 
        #     os.rename(src, dst)
        # else :
        #     cmd = f'mv {src} {dst}' 
        #     self.run_command(cmd, expected_outputs=[dst])
        # # self.logger.info(f"Moved file from {src} to {dst}")
		
    def make_tmp(self, path) : 
        """
        Create a temporary directory at the given path. 
        """
        tmp_dir = os.path.join(path, "tmp")
        self.mymkdir(tmp_dir)
        self.logger.info(f"Created temporary directory at {tmp_dir}")
		
    def mycp(self, src, dst, override=True) : 
        """
        Copy a file from source to destination. 
        """
        if platform.system() == "Windows" : 
            command = f"copy {src} {dst}"
        else :
            command = f"cp"
            command += " -n" if not override else ""
            command += f" {src} {dst}"
        
        self.logger.info(f"Copying file from {src} to {dst}")
        self.run_command(command, expected_outputs=[dst])
    
