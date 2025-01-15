import os
import platform 
import logging 
import numpy as np 

from cemrg_heartbuilder.common.config import configure_logging, DEFAULT_LOG_DIR
from cemrg_heartbuilder.common.CommandRunner import CommandRunner

class MeshtoolWrapper(CommandRunner) : 
    def __init__(self, debug=False, log_dir=DEFAULT_LOG_DIR, meshtool_path='') :
        super().__init__(debug, log_dir)
        self.logger = configure_logging("MeshtoolWrapper")
        self.meshtool_path = meshtool_path

        self.simplify_cmd = ''
        self.simplify_topology_available = False

        self._find_simplify_topology_path()

        
    def _find_simplify_topology_path(self) :
        # walk meshtool_path and find standalones folder
        if self.meshtool_path == '' :
            self.logger.error('Meshtool path not set. Simplify topology will not be available')
            return
        
        standalone_path = os.path.join(self.meshtool_path, 'standalones')
        if not os.path.exists(standalone_path) :
            self.logger.error('Standalones folder not found. Simplify topology will not be available')
            return
        
        # find simplify_tag_topology
        self.simplify_cmd = os.path.join(standalone_path, 'simplify_tag_topology')
        if os.path.exists(self.simplify_cmd) :
            self.simplify_topology_available = True
            self.logger.info('Simplify topology found')

    def extract_mesh(self, msh_path, tags, submsh_path, ifmt='carp_txt', normalise=False) :
        # tags is a string starting with -tags=
        cmd = f'meshtool extract mesh -msh={msh_path} {tags} -submsh={submsh_path} -ifmt={ifmt}'
        cmd += ' -norm' if normalise else ''
        exts = ['elem', 'pts'] if ifmt == 'carp_txt' else ['vtk']

        expected_outputs = [f'{submsh_path}.{ext}' for ext in exts]
        self.run_command(cmd, expected_outputs)

    def convert(self, imsh_path, omsh_path, ifmt='', ofmt='vtk') :
        cmd = f'meshtool convert -imsh={imsh_path} -omsh={omsh_path} -ofmt={ofmt}'
        exts = ['elem', 'pts'] if ofmt == 'carp_txt' else ['vtk']
        if ifmt != '' :
            cmd += f' -ifmt={ifmt}'
        self.run_command(cmd, [f'{omsh_path}.{ext}' for ext in exts])

    def simplify_topology(self, msh_path, outmsh_path, neigh=50, ifmt='carp_txt', ofmt='carp_txt') :
        if not self.simplify_topology_available :
            self.logger.error('Simplify topology not available')
            return
        
        cmd = f'{self.simplify_cmd} -msh={msh_path} -outmsh={outmsh_path} -neigh={neigh} -ifmt={ifmt} -ofmt={ofmt}'
        exts = ['elem', 'pts'] if ifmt == 'carp_txt' else ['vtk']

        expected_outputs = [f'{outmsh_path}.{ext}' for ext in exts]
        self.run_command(cmd, expected_outputs)

    def smooth_mesh(self, msh_path, tags, smth, outmsh_path, ifmt='carp_txt', ofmt='carp_txt') :
        cmd = f'meshtool smooth mesh -msh={msh_path} {tags} -smth={smth} -outmsh={outmsh_path} -ifmt={ifmt} -ofmt={ofmt}'
        exts = ['elem', 'pts'] if ifmt == 'carp_txt' else ['vtk']

        expected_outputs = [f'{outmsh_path}.{ext}' for ext in exts]
        self.run_command(cmd, expected_outputs)

    def extract_surface(self, msh_path, surf_path, ofmt='vtk', op_tag_base='') :
        cmd = f'meshtool extract surface -msh={msh_path} -surf={surf_path} -ofmt={ofmt}'
        if op_tag_base != '' :
            cmd += f' -op={op_tag_base}'
        exts = ['pts', 'elem'] if ofmt == 'carp_txt' else ['vtk']
        expected_outputs = [f'{surf_path}.surfmesh.{ext}' for ext in exts]

        self.run_command(cmd, expected_outputs)
    
    def extract_unreachable(self, msh_path, submsh_path, ofmt='vtk', ifmt='') :
        cmd = f'meshtool extract unreachable -msh={msh_path} '
        if ifmt != '' :
            cmd += f' -ifmt={ifmt} '
        
        if type(ofmt) == list :
            cmd_append = ' '.join([f'-ofmt={fmt}' for fmt in ofmt])
        else :
            cmd_append = f' -ofmt={ofmt}'

        cmd += cmd_append

        cmd += f' -submsh={submsh_path}'
            
        
        self.run_command(cmd)

    def map(self, submesh, files_str, outdir, mode_str='m2s') : 
        cmd = f'meshtool map -submsh={submesh} -files={files_str} -outdir={outdir} -mode={mode_str}'
        self.run_command(cmd)

    def interpolate(self, type_str, omsh, idat, odat) : 
        if type_str not in ['node2elem', 'elem2node'] :
            self.logger.error('Invalid interpolation type')
            return
        
        cmd = f'meshtool interpolate {type_str} -omsh={omsh} -idat={idat} -odat={odat}'
        self.run_command(cmd, [odat])

    def interpolate_node2elem(self, omsh, idat, odat) :
        self.interpolate('node2elem', omsh, idat, odat)

    def interpolate_elem2node(self, omsh, idat, odat) :
        self.interpolate('elem2node', omsh, idat, odat)

    def insert_data(self, msh, submsh, submsh_data, odat, mode) : 
        cmd = f'meshtool insert data -msh={msh} -submsh={submsh} -submsh_data={submsh_data} -odat={odat} -mode={mode}'
        self.run_command(cmd)

    def insert_meshdata(self, msh, imsh, op, outmsh) : 
        cmd = f'meshtool insert meshdata -msh={msh} -imsh={imsh} -op={op} -outmsh={outmsh}'
        self.run_command(cmd) 

    def insert_submesh(self, msh, submsh, outmsh, ofmt) : 
        cmd = f'meshtool insert mesh -msh={msh} -submsh={submsh} -outmsh={outmsh} -ofmt={ofmt}'
        exts = ['pts', 'elem'] if ofmt == 'carp_txt' else ['vtk']

        self.run_command(cmd, [f'{outmsh}.{ext}' for ext in exts])

    def generate_fibres(self, msh, op, outmsh) : 
        cmd = f'meshtool generate fibres -msh={msh} -op={op} -outmsh={outmsh}'
        self.run_command(cmd, [f'{outmsh}.vtk'])
