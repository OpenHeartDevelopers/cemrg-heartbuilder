import os
import json

import sys
import subprocess

import numpy as np

import cemrg_heartbuilder.modeling.file_utils as fu
import cemrg_heartbuilder.modeling.meshtools_utils as mu
import cemrg_heartbuilder.modeling.mesh_utils as mmu
import cemrg_heartbuilder.modeling.linalg_utils as lau
from cemrg_heartbuilder.common.json_utils import load_json, save_json
from cemrg_heartbuilder.modeling.uvc_landmarks import select_landmarks

from cemrg_heartbuilder.modeling.carp_wrapper import CarpWrapper
from cemrg_heartbuilder.common.MeshtoolWrapper import MeshtoolWrapper
from cemrg_heartbuilder.common.ioutils import BasicCommands, copy_file_no_header
from cemrg_heartbuilder.common.config import configure_logging, DEFAULT_LOG_DIR
# TODO: move define_fascicles and combine_electrode to a proper utils module
from cemrg_heartbuilder.modeling.scripts.main_electrodes import define_fascicles, combine_electrode
milog = configure_logging(log_name=__name__)

SDIR = {
    'mesh' : 'meshing/myocardium_OUT/myocardium',
    'uvc' : 'surfaces_uvc',
    'uvc_la' : 'surfaces_uvc_LA',
    'uvc_ra' : 'surfaces_uvc_RA', 
    'uac' : 'atrial_fibres/UAC',
    'presims' : 'pre_simulation',
    'sims' : 'sims_folder', 
    'scenarios' : 'scenarios'
}
FIBRE_ANGLES = {
    'alpha_endo' : '60',
    'alpha_epi' : '-60',
    'beta_endo' : '-65',
    'beta_epi' : '25'
}
NP=20


class FourChamberModeler():
    def __init__(self, heart_folder='', fully_automatic=True, debug=False) -> None:
        self.fch_meshname = 'myocardium_bayer'
        self._heart_folder = heart_folder
        self._angles = FIBRE_ANGLES
        self._debug = False
        self.fully_automatic = fully_automatic
        self.bcmd = BasicCommands()
        self.mw = MeshtoolWrapper(debug=debug)
        self.carp_runner = CarpWrapper(debug=debug)
        self.subdirs = SDIR
    
    # helper functions 
    def HEART(self, folder):
        if self._heart_folder == '':
            msg = "Heart main folder not set"
            milog.error(msg)
            raise ValueError(msg)
        return os.path.join(self._heart_folder, folder)
    
    def HEART_SUB(self, sdir, folder):
        return os.path.join(self.HEART(SDIR[sdir]), folder)
    
    def set_sdir_type(self, type, folder_name) : 
        if type not in SDIR.keys():
            msg = f"Invalid subfolder identifier: {type}"
            milog.error(msg)
            raise ValueError(msg)
        
        self.subdirs[type] = folder_name

    def MESH(self, folder='') : 
        return os.path.join(self.HEART(self.subdirs['mesh']), folder)
    
    def SURF(self, folder, which):
        if which not in self.subdirs.keys():
            msg = f"Invalid subfolder identifier: {which}"
            milog.error(msg)
            raise ValueError(msg)
        
        return os.path.join(self.HEART(self.subdirs[which]), folder)
    
    def SURF_FOLDER(self, folder) : 
        return self.SURF(folder, 'uvc')
    
    def SURF_FOLDER_LA(self, folder) :
        return self.SURF(folder, 'uvc_la')
    
    def SURF_FOLDER_RA(self, folder) :
        return self.SURF(folder, 'uvc_ra')
    
    def SIMS(self, folder) :
        return self.HEART_SUB('sims', folder)

    def set_fibres_angles_dict(self, angles:dict):
        self._angles = angles

    def set_log_dir(self, log_dir):
        self.mw.set_log_dir(log_dir)
        self.carp_runner.set_log_dir(log_dir)
    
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
    
    def check_dir_and_ask(self, path):
        if os.path.exists(path):
            path = path[:-1] if path[-1] == '/' else path
            if self.fully_automatic:
                milog.warning(f"Directory {path} already exists. Automatic mode: creating backup.")
                self.bcmd.mymv(path, f'{path}_backup')
            else:
                msg = f"\nDirectory {path} already exists. Do you want to overwrite it? (y/n/b)"
                msg += '\n\ny: yes, n: no, b: create backup'
                milog.warning(msg)
                response = input().strip()
                if response.lower() == 'y':
                    self.bcmd.myrm_dir(path)
                elif response.lower() == 'b':
                    self.bcmd.mymv(path, f'{path}_backup')
                else:
                    msg = "Cannot run CARP command without overwriting the directory (use b to create backup)"
                    milog.error(msg)
                    raise ValueError(msg)
        
    # main functions
    def main_uvc_process(self, input_tags: str, etags:str, apex_septum:str, msh_subpath=SDIR['mesh']):
        self.set_sdir_type('mesh', msh_subpath)
        meshname = self.MESH()

        milog.info(" ## Calculating UVCs for the BiV mesh ##")
        biv_etags = self.SURF_FOLDER('BiV/etags.sh')
        model_name = self.SURF_FOLDER('BiV/BiV')
        odir = self.SURF_FOLDER('BiV/uvc/')
        self.check_dir_and_ask(odir)
        
        self.bcmd.mycp(os.path.join(etags, 'etags.sh'), biv_etags)
        self.carp_runner.w_mguvc(model_name, 'biv', 'biv', NP, biv_etags, odir, laplace_solution=True)

        ndata_list = ['BiV/uvc/BiV.uvc_phi.dat', 'BiV/uvc/BiV.uvc_z.dat', 'BiV/uvc/BiV.uvc_ven.dat', 'BiV/uvc/BiV.uvc_rho.dat']
        ndata_list = [self.SURF_FOLDER(n) for n in ndata_list]
        output_name = self.SURF_FOLDER('BiV/uvc/uvc')
        self.carp_runner.w_GlVTKConvert(meshname=model_name, nodedata_list=ndata_list, elemdata_list=[], output=output_name, trim_names=True)

        ndata_list = ['BiV/uvc/BiV.sol_apba_lap.dat', 'BiV/uvc/BiV.sol_rvendo_lap.dat', 'BiV/uvc/BiV.sol_endoepi_lap.dat', 'BiV/uvc/BiV.sol_lvendo_lap.dat']
        ndata_list = [self.SURF_FOLDER(n) for n in ndata_list]
        output_name = self.SURF_FOLDER('BiV/uvc/laplace')
        self.carp_runner.w_GlVTKConvert(meshname=model_name, nodedata_list=ndata_list, elemdata_list=[], output=output_name, trim_names=True)

        if self.fully_automatic:
            select_landmarks(heartFolder=self._heart_folder, input_tags=input_tags, msh_subpath=msh_subpath)

        milog.info(" ## Calculating UVCs for the la mesh ##")
        la_etags = self.SURF_FOLDER_LA('la/etags.sh')
        model_name = self.SURF_FOLDER_LA('la/la')
        odir = self.SURF_FOLDER_LA('la/uvc/')
        self.check_dir_and_ask(odir)

        self.bcmd.mycp(os.path.join(etags, 'etags_la.sh'), la_etags)
        self.carp_runner.w_mguvc(model_name, 'lv', 'lv', NP, la_etags, odir, laplace_solution=True, custom_apex=True, id='$MESH/UVC_ek')

        ndata_list = ['la/uvc/la.uvc_phi.dat', 'la/uvc/la.uvc_z.dat', 'la/uvc/la.uvc_ven.dat', 'la/uvc/la.uvc_rho.dat']
        ndata_list = [self.SURF_FOLDER_LA(n) for n in ndata_list]
        output_name = self.SURF_FOLDER_LA('la/uvc/uvc')
        self.carp_runner.w_GlVTKConvert(meshname=model_name, nodedata_list=ndata_list, elemdata_list=[], output=output_name, trim_names=True)

        milog.info(" ## Calculating UVCs for the ra mesh ##")
        ra_etags = self.SURF_FOLDER_RA('ra/etags.sh')
        model_name = self.SURF_FOLDER_RA('ra/ra')
        odir = self.SURF_FOLDER_RA('ra/uvc/')
        self.check_dir_and_ask(odir)

        self.bcmd.mycp(os.path.join(etags, 'etags_ra.sh'), ra_etags)
        self.carp_runner.w_mguvc(model_name, 'lv', 'lv', NP, ra_etags, odir, laplace_solution=True, custom_apex=True, id='$MESH/UVC_ek')

        ndata_list = ['ra/uvc/ra.uvc_phi.dat', 'ra/uvc/ra.uvc_z.dat', 'ra/uvc/ra.uvc_ven.dat', 'ra/uvc/ra.uvc_rho.dat']
        ndata_list = [self.SURF_FOLDER_RA(n) for n in ndata_list]
        output_name = self.SURF_FOLDER_RA('ra/uvc/uvc')

        self.carp_runner.w_GlVTKConvert(meshname=model_name, nodedata_list=ndata_list, elemdata_list=[], output=output_name, trim_names=True)

    def main_fibres_process(self, msh_path, fch_path, fch_name, angles_dict=FIBRE_ANGLES) :
        milog.info("## Calculating fibres on the BiV mesh ##" ) 
        MSHPATH = lambda x : os.path.join(msh_path, x)
        self.set_fibres_angles_dict(angles_dict)
        
        meshname = MSHPATH('BiV')
        uvc_apba = MSHPATH('uvc/BiV.sol_apba_lap.dat')
        uvc_endoepi = MSHPATH('uvc/BiV.sol_endoepi_lap.dat')
        uvc_lv = MSHPATH('uvc/BiV.sol_lvendo_lap.dat')
        uvc_rv = MSHPATH('uvc/BiV.sol_rvendo_lap.dat')
        output = MSHPATH(self.get_meshname_fibres('fibres_bayer'))

        self.carp_runner.w_GlRuleFibres(meshname, uvc_apba, uvc_endoepi, uvc_lv, uvc_rv, output, angles_dict, type='biv')

        milog.info("## Substituted biv.lon with new fibres ##")
        self.bcmd.mycp(output, MSHPATH('BiV.lon'))

        milog.info("## Generating elements centres ##")
        output = MSHPATH('BiV_elem_centres.pts')
        self.carp_runner.w_GlElemCenters(meshname, output)

        milog.info("## Correcting fibre orientation ##")
        mmu.correct_fibres(meshname)

        milog.info("## Substituted biv.lon with new fibres ##")
        self.bcmd.mycp(MSHPATH('BiV_corrected.lon'), MSHPATH('BiV.lon'))

        milog.info("## Converting for visualisation with Paraview ##")
        self.mw.convert(meshname, f'{MSHPATH("BiV_fibres")}', ofmt='vtk')

        milog.info('## Copying myocardium mesh into surfaces folder ##') 
        original_mesh_files = self.HEART(f'{SDIR["mesh"]}.*') 
        self.bcmd.mycp(original_mesh_files, fch_path) 

        milog.info('## Inserting in submesh ##')
        gen_fibres_mesh = os.path.join(fch_path, fch_name)
        self.set_fch_meshname(f'{fch_name}_bayer')
        inserted_mesh = os.path.join(fch_path, self.get_meshname_fibres(self.fch_meshname))
        self.mw.generate_fibres(gen_fibres_mesh, 2, gen_fibres_mesh)
        self.mw.insert_submesh(gen_fibres_mesh, meshname, inserted_mesh, 'carp_txt')
        self.mw.convert(inserted_mesh, inserted_mesh, 'carp_txt', 'vtk_bin')

        milog.info('## Done ##')

    def main_mesh_process(self, meshname, surface, input_tags_file, raa_apex, outdir=SDIR['uac']) :
        meshname = self.HEART(meshname)
        outdir = self.HEART(outdir)
        OUTD = lambda x : os.path.join(outdir, x)

        BI_FOLDER = OUTD('biatrial')
        LA_FOLDER = OUTD('la')
        RA_FOLDER = OUTD('ra')

        self.bcmd.mymkdir(BI_FOLDER)
        self.bcmd.mymkdir(LA_FOLDER)
        self.bcmd.mymkdir(RA_FOLDER)

        input_tags = load_json(input_tags_file)

        mu.meshtool_extract_biatrial(meshname, outdir, input_tags)
        mu.meshtool_extract_LA(outdir, input_tags)
        mu.meshtool_extract_RA(outdir, input_tags)
        mu.meshtool_extract_surfaces(meshname, outdir, input_tags, export_sup_inf=True, rm_vv_from_aa=True, surface=surface)

        mu.export_vtk_meshes_caroline(outdir, raa_apex_file=None, surface=surface)

        self.bcmd.mymkdir(OUTD('Landmarks'))
        self.bcmd.mymkdir(OUTD('Landmarks/LA'))
        self.bcmd.mymkdir(OUTD('Landmarks/RA'))

        cp_files = [
            (OUTD("LA_epi/prodLaLandmarks.txt"), OUTD("Landmarks/LA/prodRaLandmarks.txt")),
            (OUTD("LA_epi/prodLaRegion.txt"), OUTD("Landmarks/LA/prodRaRegion.txt")),
            (OUTD("RA_epi/prodRaLandmarks.txt"), OUTD("Landmarks/RA/")),
            (OUTD("RA_epi/prodRaRegion.txt"), OUTD("Landmarks/RA/"))
        ]

        for src, dst in cp_files:
            self.bcmd.mycp(src, dst)

        self.bcmd.myrm_dir(os.path.join(outdir, 'tmp')) # not sure this is OK to delete

        mu.recompute_raa_base(outdir, raa_apex, OUTD('RA_epi/prodRaRegion.txt'), scale=0.001, surface=surface)
        mu.scale_landmarks(OUTD('RA_epi/prodRaLandmarks.txt'), scale=0.001)
        
        mu.scale_landmarks(OUTD('LA_epi/prodLaLandmarks.txt'), scale=0.001)
        mu.scale_landmarks(OUTD('LA_epi/prodLaRegion.txt'), scale=0.001)

        cp_files = [
            (OUTD("LA_epi/prodLaLandmarks.txt"), OUTD("LA_endo/prodLaLandmarks.txt")),
            (OUTD("LA_epi/prodLaRegion.txt"), OUTD("LA_endo/prodLaRegion.txt")),	
            (OUTD("LA_epi/prodLaLandmarks.txt"), OUTD("Landmarks/LA/prodRaLandmarks.txt")),
            (OUTD("LA_epi/prodLaRegion.txt"), OUTD("Landmarks/LA/prodRaRegion.txt")),	
            (OUTD("RA_epi/prodRaLandmarks.txt"), OUTD("RA_endo/prodRaLandmarks.txt")),
            (OUTD("RA_epi/prodRaRegion.txt"), OUTD("RA_endo/prodRaRegion.txt")),
            (OUTD("RA_epi/prodRaLandmarks.txt"), OUTD("Landmarks/RA/")),
            (OUTD("RA_epi/prodRaRegion.txt"), OUTD("Landmarks/RA/"))
        ]

        for src, dst in cp_files:
            self.bcmd.mycp(src, dst)

        # self.bcmd.myrm_dir(os.path.join(outdir, 'tmp'))

        convert_list = [
            (OUTD('LA_endo/LA_endo.vtk'), OUTD('LA_endo/LA_only')),
            (OUTD('LA_epi/LA_epi.vtk'), OUTD('LA_epi/LA_only')),
            (OUTD('RA_endo/RA_endo.vtk'), OUTD('RA_endo/RA_only')),
            (OUTD('RA_epi/RA_epi.vtk'), OUTD('RA_epi/RA_only'))
        ]

        for msh_vtk, msh_carp in convert_list:
            self.mw.convert(msh_vtk, msh_carp, 'vtk', 'carp_txt')

        milog.info('## Done ##')

    ATRIUM_CHOICES = ['la', 'ra']
    def main_laplace_process(self, atrium, parfiles_path) :
        def helper_surf_to_vtx(input_surf, output_vtx):
            _surf = fu.read_elem(input_surf, el_type='Tr', tags=False)
            _vtx = fu.surf2vtx(_surf)
            fu.write_vtx(output_vtx, _vtx, init_row=2)

        atrium = atrium.lower()
        if atrium not in self.ATRIUM_CHOICES:
            msg = f"Invalid atrium choice: {atrium}"
            milog.error(msg)
            raise ValueError(msg)
        
        fch_mesh = os.path.join(SDIR['uvc'], 'myocardium_bayer_60_-60') 
        UACFOLDER = self.HEART(SDIR['uac'])
        FCH = self.HEART(fch_mesh)
        
        meshname = os.path.join(UACFOLDER, f'{atrium}/{atrium}')
        endo = os.path.join(UACFOLDER, f'{atrium}/{atrium}_endo.surf')
        epi = os.path.join(UACFOLDER, f'{atrium}/{atrium}_epi.surf')
        outdir = os.path.join(UACFOLDER, f'{atrium}/endo_epi')

        milog.info(f'## Runing endo-epi Laplace on {meshname}')
        milog.info('## Converting surfaces to vtx files ##')

        helper_surf_to_vtx(endo, f'{endo}.vtx')
        helper_surf_to_vtx(epi, f'{epi}.vtx')

        milog.info('## Running Laplace solution endo to epi ##')
        self.carp_runner.w_carp_pt(parfiles_path, simID=outdir, meshname=meshname, stim0=endo, stim1=epi)

        milog.info('## Converting igb to .dat file ##')
        self.carp_runner.w_igbextract(f'{outdir}/phie.igb', f'{outdir}/phie.dat')

        milog.info('## Converting to VTK to visualize ##')
        self.carp_runner.w_GlVTKConvert(meshname=meshname, nodedata_list=[f'{outdir}/phie.dat'], output=f'{outdir}/laplace_endo_epi', trim_names=True)

        milog.info('## Done ##')

    def main_surf_to_volume_process(self, atrium) :
        atrium = atrium.lower()
        if atrium not in self.ATRIUM_CHOICES:
            msg = f"Invalid atrium choice: {atrium}"
            milog.error(msg)
            raise ValueError(msg)
        
        uac_folder = self.HEART(SDIR['uac'])
        
        meshname = os.path.join(uac_folder, f'{atrium}/{atrium}')
        meshname_uac = os.path.join(uac_folder, f'{atrium.upper()}_endo/Fibre_endo_l')
        endo_fibres = os.path.join(uac_folder, f'{atrium.upper()}_endo/Fibre_endo_l.lon')
        epi_fibres = os.path.join(uac_folder, f'{atrium.upper()}_endo/Fibre_epi_l.lon')
        endo_epi_laplace = os.path.join(uac_folder, atrium, 'endo_epi/phie.dat') 
        outmeshname = os.path.join(uac_folder, atrium, f'{atrium}_fibres_l')

        milog.info('## Mapping fibres from 2D to 3D ##')
        mmu.laplace_endo2elem(meshname, endo_epi_laplace)

        milog.info('## Computing element centers on both meshes 3D and 2D meshes ##')
        mmu.compute_elemCenters(meshname, el_type='Tt')
        mmu.compute_elemCenters(meshname_uac, el_type='Tr')

        milog.info('## Mapping fibres ##')
        endo_epi_laplace_el = f'{endo_epi_laplace[:-4]}_el.dat'
        meshname_elem_centers = f'{meshname}_elemCenters.pts'
        meshname_uac_elem_centers = meshname_uac + '_elemCenters.pts'
        outmsh_ext = f'{outmeshname}.lon'
        mmu.map_fibres_3d(endo_epi_laplace_el, meshname_elem_centers, meshname_uac_elem_centers, endo_fibres, epi_fibres, outmsh_ext, f'{meshname}_endo_to_3d.map')

        milog.info('## Finding sheet direction ##')
        msh_transmural = f'{meshname}_transmural.lon'
        msh_rot_axes = f'{meshname}_rotation_axes.lon'
        msh_sheet = f'{outmeshname}_sheet'
        mmu.find_transmural_direction(meshname, meshname_uac, meshname_elem_centers, meshname_uac_elem_centers, msh_transmural)
        lau.find_rotation_axes(outmsh_ext, msh_transmural, msh_rot_axes)
        lau.make_sheet_orthogonal(outmsh_ext, msh_transmural, msh_rot_axes, f'{msh_sheet}.lon')

        milog.info('## Converting to VTK for visualization ##')
        self.bcmd.mycp(f'{meshname}.elem', f'{msh_sheet}.elem')
        self.bcmd.mycp(f'{meshname}.pts', f'{msh_sheet}.pts')
        self.mw.convert(f'{msh_sheet}', f'{msh_sheet}', '', 'vtk')

        milog.info('## Done ##')

    def main_mapping_to_biatrial(self, atrium) : 
        atrium = atrium.lower()
        if atrium not in self.ATRIUM_CHOICES:
            msg = f"Invalid atrium choice: {atrium}"
            milog.error(msg)
            raise ValueError(msg)
        
        uac_folder = self.HEART(SDIR['uac'])
        uacp = lambda x : os.path.join(uac_folder, x)

        cp_files = [
            (uacp(f'{atrium}/{atrium}.nod'), uacp(f'{atrium}/{atrium}_fibres_l_sheet.nod')), 
            (uacp(f'{atrium}/{atrium}.eidx'), uacp(f'{atrium}/{atrium}_fibres_l_sheet.eidx')),   
        ]

        ## start here

    def _create_san(self):
        """Extract the SAN vtx by mapping the MappedScalar_SAN scalar from RA_endo onto the full mesh."""
        PRESIM = lambda x: self.HEART_SUB('presims', x)
        uac_ra_endo = os.path.join(self._heart_folder, 'atrial_fibres', 'UAC', 'RA_endo')

        san_tags = np.loadtxt(os.path.join(uac_ra_endo, 'MappedScalar_SAN.dat'), dtype=float)
        ra_endo_pts = fu.read_pts(os.path.join(uac_ra_endo, 'RA_only.pts'))
        fourch_pts = fu.read_pts(PRESIM('myocardium_AV_FEC_BB.pts'))

        def _to_key(point, decimals):
            mult = 10 ** decimals
            return tuple(mult * np.floor(x / mult) for x in point)

        finished = False
        N = 0
        count = 0
        while not finished:
            fourch_dict = {_to_key(elem, N): idx for idx, elem in enumerate(fourch_pts)}
            san_vtx_ra_endo = np.where(san_tags > 0)
            san_pts = ra_endo_pts[san_vtx_ra_endo, :]
            san_vtx_fourch = np.array([fourch_dict.get(_to_key(p, N)) for p in san_pts[0]])
            n_none = np.sum(san_vtx_fourch == None)
            if n_none == 0 or count > 3:
                finished = True
            else:
                milog.info('Could not find all SAN points. Increasing decimal precision...')
                count += 1
                N += 1
            if count > 3:
                raise RuntimeError('Could not find SAN points after 4 attempts')

        output_filename = PRESIM('SAN.vtx')
        fu.write_vtx(filename=output_filename, vtx=san_vtx_fourch)
        milog.info(f'SAN vtx file created: {output_filename}')

    def _create_san_from_point(self, radius=2000.0):
        """Define the SAN vtx as a sphere around a manually identified seed point."""
        PRESIM = lambda x: self.HEART_SUB('presims', x)
        san_point_file = PRESIM('SAN_point.vtx')
        fourch_pts = fu.read_pts(PRESIM('myocardium_AV_FEC_BB.pts'))

        if not os.path.exists(san_point_file):
            fu.write_vtx(filename=san_point_file, vtx=np.array([0], dtype=int))
            if self.fully_automatic:
                milog.warning(
                    f'SAN_point.vtx not found; placeholder created at {san_point_file}. '
                    'Populate it with the correct node index before running simulation.'
                )
            else:
                print('Select a point for the SAN stimulus behind the SVC')
                choice = input('Have you selected the point? [y/n] ')
                while choice.strip() != 'y':
                    choice = input('Have you selected the point? [y/n] ')

        san_vtx_point = fu.read_vtx(san_point_file)
        distance = np.linalg.norm(fourch_pts - fourch_pts[san_vtx_point, :], axis=1)
        electrode_idx = np.where(distance <= radius)[0]
        fu.write_vtx(PRESIM('SAN.vtx'), electrode_idx, init_row=2)

    def main_electrodes_process(self, fascicles_settings_file):
        """Orchestrate ventricular fascicle and SAN electrode creation."""
        PRESIM = lambda x: self.HEART_SUB('presims', x)

        bivuvc_file = self.SURF_FOLDER('BiV/uvc/BiV.uvc')
        bivuvc_no_header = self.SURF_FOLDER('BiV/uvc/BiV_no_header.uvc')
        copy_file_no_header(bivuvc_file, bivuvc_no_header, skip_lines=1)

        with open(fascicles_settings_file, 'r') as f:
            fascicles_settings = json.load(f)

        milog.info('## Defining ventricular fascicle electrodes ##')
        define_fascicles(
            bivpts_file=self.SURF_FOLDER('BiV/BiV.pts'),
            bivnod_file=self.SURF_FOLDER('BiV/BiV.nod'),
            bivuvc_file=bivuvc_no_header,
            fascicles_settings=fascicles_settings,
            output_folder=PRESIM(''),
            header_uvc=0
        )

        vtx_lv = [PRESIM(e) for e in ['LVsept.vtx', 'LVpost.vtx', 'LVant.vtx']]
        vtx_rv = [PRESIM(e) for e in ['RVsept.vtx', 'RVmod.vtx']]
        combine_electrode(vtx_file_list=vtx_lv, vtx_file_out=PRESIM('fascicles_lv.vtx'))
        combine_electrode(vtx_file_list=vtx_rv, vtx_file_out=PRESIM('fascicles_rv.vtx'))

        milog.info('## Defining SAN electrode ##')
        if self.fully_automatic:
            self._create_san()
        else:
            self._create_san_from_point(radius=fascicles_settings['SAN']['radius'])

        milog.info('## Converting vtx to pts for quality check ##')
        fu.vtx2pts(vtx_file=PRESIM('fascicles_lv.vtx'), pts_file=PRESIM('myocardium_AV_FEC_BB.pts'))
        fu.vtx2pts(vtx_file=PRESIM('fascicles_rv.vtx'), pts_file=PRESIM('myocardium_AV_FEC_BB.pts'))
        fu.vtx2pts(vtx_file=PRESIM('SAN.vtx'),          pts_file=PRESIM('myocardium_AV_FEC_BB.pts'))

        milog.info('## Done ##')
