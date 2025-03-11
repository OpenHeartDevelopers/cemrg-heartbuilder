import math
import os
import numpy as np
import pyvista as pv
import imageio
import glob

from cemrg_heartbuilder.modeling.file_utils import carp_to_pyvista 
from cemrg_heartbuilder.common.json_utils import load_json
from cemrg_heartbuilder.common.config import configure_logging

from cemrg_heartbuilder.simulation.toolbox import MAX_AT

logger = configure_logging(log_name=__name__)

DEFAULT_CAMERA_SETTINGS = {
    "anterior": {"azimuth": 0, "elevation": 0},
    "posterior": {"azimuth": 180, "elevation": 0},
}

def print_screenshot_video(plt_msh: pv.UnstructuredGrid,
						   binary_vector,
						   screenshot_name:str,
						   camera_settings,
						   title=None,
						   fig_w=1200,
						   fig_h=1200,
						   inactive_color="gray",
						   active_color="darkred",
						   view="anterior",
						   opacity=1.0):

	plotter = pv.Plotter(off_screen=True)
	plotter.background_color = 'white'

	plt_msh.point_data["at"] = binary_vector

	msh = plotter.add_mesh(plt_msh,opacity=opacity, scalars="at", cmap=[inactive_color,active_color], clim=np.array([0.,1.]))

	plotter.remove_scalar_bar()

	plotter.camera.azimuth = camera_settings[view]["azimuth"]
	plotter.camera.elevation = camera_settings[view]["elevation"]

	plotter.add_title(title, font_size=12, font="arial", color="black")
	
	plotter.screenshot(filename=screenshot_name,  transparent_background=None,  return_img=True, window_size=[fig_w,fig_h])
	logger.info(f'Screenshot saved: {screenshot_name}')
	plotter.close()
	
def print_screenshot(plt_msh: pv.UnstructuredGrid, bool_vector, name:str, camera_settings:dict, screenshot_settings:dict) : 
	title = screenshot_settings['title'] 
	fig_w = screenshot_settings['fig_w']
	fig_h = screenshot_settings['fig_h']
	inactive_color = screenshot_settings['inactive_color']
	active_color = screenshot_settings['active_color']
	view = screenshot_settings['view']
	opacity = screenshot_settings['opacity']
	args = (plt_msh, bool_vector, name, camera_settings, title, fig_w, fig_h, inactive_color, active_color, view, opacity)
	
	print_screenshot_video(*args)
	
	
def make_activation_video(meshname:str, activation_file, video_folder, camera_file, inactive_color="lightgray", active_color="firebrick", view="anterior", opacity=1.0, num_imgs=100):
    
    if camera_file is None or camera_file == "":
        camera_settings = DEFAULT_CAMERA_SETTINGS.copy()
    else:
        camera_settings = load_json(camera_file, DEFAULT_CAMERA_SETTINGS)
        
    plt_msh = carp_to_pyvista(meshname)
    act = np.loadtxt(activation_file, dtype=float)

    t0 = float(math.floor(np.min(act[act>0.0])))
    tend = float(math.ceil(np.max(act[act<MAX_AT])))
    
    act[act < 0.0] = tend + 10.0
    count = 0

    for t in np.linspace(t0, tend, num=num_imgs):  # Generate 100 frames between t0 and tend
        binary_vector = (act <= t)
        scr_name = os.path.join(video_folder, f"act_{count:03d}.png")
        screenshot_settings = {
            'title': f"time = {t:.2f} ms",
            'fig_w': 1200,
            'fig_h': 1200,
            'inactive_color': inactive_color,
            'active_color': active_color,
            'view': view,
            'opacity': opacity
        }
        logger.info(f'Creating screenshot: {screenshot_settings["title"]}')
        print_screenshot(plt_msh, binary_vector, scr_name, camera_settings, screenshot_settings)
        count += 1

def convert_png_folder_to_gif(png_folder: str, gif_name: str, fps: int = 10):
    images = []
    # Sorting ensures frames are in order (if they have a naming convention)
    file_list = sorted(glob.glob(os.path.join(png_folder, "*.png")))
    for filename in file_list:
        images.append(imageio.imread(filename))
    
    # Save the gif to loop indefinitely using loop=0
    print(f'Saving gif: {gif_name}')
    imageio.mimsave(gif_name, images, fps=fps, loop=0)
    print(f'Gif saved: {gif_name}')
