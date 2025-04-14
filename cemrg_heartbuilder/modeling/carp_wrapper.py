import os 
import json 

import sys
import subprocess

import cemrg_heartbuilder.modeling.file_utils as fu
import cemrg_heartbuilder.modeling.meshtools_utils as mu
import cemrg_heartbuilder.modeling.mesh_utils as mmu
import cemrg_heartbuilder.modeling.linalg_utils as lau
from cemrg_heartbuilder.common.json_utils import load_json, save_json
from cemrg_heartbuilder.modeling.uvc_landmarks import select_landmarks

from cemrg_heartbuilder.common.CommandRunner import CommandRunner
from cemrg_heartbuilder.common.ioutils import BasicCommands
from cemrg_heartbuilder.common.config import configure_logging, DEFAULT_LOG_DIR
milog = configure_logging(log_name=__name__) 

SDIR = {
    'mesh' : 'meshing/myocardium_OUT/myocardium',
    'uvc' : 'surfaces_uvc',
    'uvc_la' : 'surfaces_uvc_LA',
    'uvc_ra' : 'surfaces_uvc_RA', 
    'uac' : 'atrial_fibres/UAC'
}
FIBRE_ANGLES = {
    'alpha_endo' : '60',
    'alpha_epi' : '-60',
    'beta_endo' : '-65',
    'beta_epi' : '25'
}
NP=20
IGBEXTRACT_OFMT=['ascii', 'ascii_1pLn']

class CarpWrapper(CommandRunner): 
    def __init__(self, heart_folder='', debug=False, log_dir=DEFAULT_LOG_DIR) -> None:
        super().__init__(debug, log_dir)
        self.fch_meshname = 'myocardium_bayer'
        self._heart_folder = heart_folder
        self._debug = False
        self.bcmd = BasicCommands()

    def set_fibres_angles(self, angles:dict):
        self._angles = angles

    def set_log_dir(self, log_dir):
        super().set_log_dir(log_dir)
    
    def set_fibres_angles(self, alpha_endo, alpha_epi, beta_endo, beta_epi):
        self._angles = {
            'alpha_endo' : f'{alpha_endo}',
            'alpha_epi' : f'{alpha_epi}',
            'beta_endo' : f'{beta_endo}',
            'beta_epi' : f'{beta_epi}'
        }
    
    def get_fibres_angles_dict(self) :
        return self._angles

    def set_fch_meshname(self, name):
        self.fch_meshname = name

    def get_meshname_fibres(self, name = 'myocardium_bayer', ext=''):
        mshname = f'{name}_{self._angles["alpha_endo"]}_{self._angles["alpha_epi"]}'
        if ext != '':
            ext = f'.{ext}' if '.' not in ext else ext
            mshname += ext
        return mshname
        
    # wraps 
    def w_mguvc(self, model:str, input:str, output:str, np:int, tags:str, odir:str, laplace_solution=True, id=''):
        id_str = f' --ID={id}' if id else ''

        cmd = f'mguvc {id_str} --model-name {model} --input-model {input} --output-model {output} --np {np} --tags-file {tags} --output-dir {odir}'
        cmd += ' --laplace-solution' if laplace_solution else ''

        self.run_command(cmd)

    def w_GlVTKConvert(self, meshname:str, nodedata_list:list, elemdata_list:list, output:str, trim_names = True, out_fmt=''):
        def get_data_list_str(data_list, prefix):
            data_str = ''
            for data in data_list:
                data_str += f' -{prefix} {data}'
            return data_str
        nodedata = get_data_list_str(nodedata_list, 'n')
        elemdata = get_data_list_str(elemdata_list, 'e')
        outfmt = f' -F {out_fmt}' if out_fmt else ''

        cmd = f'GlVTKConvert -m {meshname} {nodedata} {elemdata} {outfmt} -o {output}'
        cmd += ' --trim-names' if trim_names else ''

        self.run_command(cmd)
    
    def w_GlRuleFibres(self, meshname:str, uvc_apba:str, uvc_epi:str, uvc_lv:str, uvc_rv:str, output:str, angles_dic=FIBRE_ANGLES, type='biv'):
        angles_str = ' '.join([f'--{k} {v}' for k,v in angles_dic.items()]) # --alpha_endo 60 --alpha_epi -60 --beta_endo -65 --beta_epi 25
        cmd = f'GlRuleFibers -m {meshname} -t {type} -a {uvc_apba} -e {uvc_epi} -l {uvc_lv} -r {uvc_rv} {angles_str} -o {output}'
        self.run_command(cmd)

    def w_GlRuleFibers(self, meshname:str, uvc_apba:str, uvc_epi:str, uvc_lv:str, uvc_rv:str, output:str, angles_dic=FIBRE_ANGLES, type='biv'):
        self.w_GlRuleFibres(meshname, uvc_apba, uvc_epi, uvc_lv, uvc_rv, output, angles_dic, type)

    def w_GlElemCenters(self, meshname:str, output:str, fmt='0', pstrat='0'):
        cmd = f'GlElemCenters -m {meshname} -f {fmt} -p {pstrat} -o {output}'

        self.run_command(cmd)

    def w_carp_pt(self, parfile:str, simID:str, meshname:str, stim0:str, stim1:str):
        cmd = f'carp.pt +F {parfile} -simID {simID} -meshname {meshname} -stimulus[0].vtx_file {stim0} -stimulus[1].vtx_file {stim1}'
        self.run_command(cmd)

    def w_igbextract(self, igb:str, out:str, ofmt='ascii', first_frame=0, last_frame=0):
        assert ofmt in IGBEXTRACT_OFMT , f'Invalid output format {ofmt}. Must be one of {IGBEXTRACT_OFMT}'

        cmd = f'igbextract {igb} -o {ofmt} --f0={first_frame} --f1={last_frame} -O {out}'
        self.run_command(cmd)

    def w_ekbatch(self, meshpath:str, initfiles_str:str, tags_str:str, tagfile='') : 
        cmd = f'ekbatch {meshpath} {initfiles_str} {tags_str}'
        if tagfile:
            cmd += f' --tagfile {tagfile}'
            
        outputs_list = [f'{ofile}.dat' for ofile in initfiles_str.split(' ')]
        self.run_command(cmd, outputs_list)       
