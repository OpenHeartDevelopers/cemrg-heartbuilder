import numpy as np
import copy
import meshio
import pyvista as pv
import vtk
import os
import sys
from vtk.util import numpy_support

from cemrg_heartbuilder.common.config import configure_logging
from cemrg_heartbuilder.common.ioutils import BasicCommands

logger = configure_logging(log_name=__name__)


def read_carp_mesh(filename, elem_type="Tt", read_tags=True):
    logger.info(f"Reading {filename}...")
    if "elem" in filename:
        filename = filename.replace(".elem", "")
    elif "pts" in filename:
        filename = filename.replace(".pts", "")

    pts = read_pts(f"{filename}.pts")
    elem = read_elem(f"{filename}.elem", el_type=elem_type, tags=read_tags)

    return pts, elem


def read_pts(filename):
    logger.info(f"Reading {filename}...")
    return np.loadtxt(filename, dtype=float, skiprows=1)


def read_elem(filename, el_type="Tt", tags=True, check_format=True):
    if check_format:
        if not filename.endswith(".elem"):
            filename += ".elem"
    logger.info(f"Reading {filename}...")
    cols_notags_dic = {"Tt": (1, 2, 3, 4), "Tr": (1, 2, 3), "Ln": (1, 2)}
    try:
        cols = cols_notags_dic[el_type]
        if tags:
            # add tags column (largest + 1)
            cols += (cols[-1] + 1,)

        return np.loadtxt(filename, dtype=int, skiprows=1, usecols=cols)

    except KeyError:
        error_msg = (
            f"element type not recognised. Accepted: {list(cols_notags_dic.keys())}"
        )
        logger.error(error_msg)
        raise Exception(error_msg)


def read_tets(elemname):
    logger.info("Preparing file... ")
    return read_elem(elemname, el_type="Tt", tags=True)


def read_lon(filename):
    logger.info(f"Reading {filename}...")
    return np.loadtxt(filename, dtype=float, skiprows=1)


def vtx2pts(vtx_file, pts_file, output_file=None):
    vtx = read_vtx(vtx_file)
    pts = read_pts(pts_file)

    pts_vtx = pts[vtx, :]
    output_path = f"{vtx_file}.pts" if output_file is None else output_file

    write_pts(pts_vtx, output_path)


def write_pts(pts, filename):
    logger.info(f"Writing {filename}...")

    # Ensure pts is a 2D array with shape (N, 3)
    pts = np.atleast_2d(pts)

    assert pts.shape[1] == 3
    with open(filename, "w") as fp:
        fp.write("{}\n".format(pts.shape[0]))
        for pnt in pts:
            fp.write("{0[0]} {0[1]} {0[2]}\n".format(pnt))
    fp.close()


DATA_TYPES = ["polydata", "ugrid"]


def read_vtk(filename, input_type="polydata"):
    if input_type not in DATA_TYPES:
        error_msg = f"Input type not recognised. Accepted: {DATA_TYPES}"
        logger.error(error_msg)
        raise Exception(error_msg)

    if input_type == "polydata":
        reader = vtk.vtkPolyDataReader()
    else:  # ugrid
        reader = vtk.vtkUnstructuredGridReader()

    logger.info(f"Reading {filename}...")
    reader.SetFileName(filename)
    reader.Update()

    return reader.GetOutput()


def get_polydata(filename) -> vtk.vtkPolyData:
    return read_vtk(filename, input_type="polydata")


def get_ugrid(filename) -> vtk.vtkUnstructuredGrid:
    return read_vtk(filename, input_type="ugrid")


def read_surf_polydata(filename):
    polydata = get_polydata(filename)

    points = numpy_support.vtk_to_numpy(polydata.GetPoints().GetData())

    faces = numpy_support.vtk_to_numpy(polydata.GetPolys().GetData())
    faces = faces.reshape((int(faces.shape[0] / 4), 4))
    faces = faces[:, 1:]

    tags = numpy_support.vtk_to_numpy(polydata.GetCellData().GetArray("elemTag"))

    logger.info("Done.")

    return points, faces, tags


def read_clipper(filename):
    polydata = get_polydata(filename)

    points = numpy_support.vtk_to_numpy(polydata.GetPoints().GetData())
    center = np.mean(points, axis=0)
    radius = np.linalg.norm(points[0, :] - center)

    logger.info("Done.")

    return center, radius


def read_nod_eidx(filename):
    idx = np.fromfile(filename, dtype=int, count=-1)

    return idx


def surf2vtx(surf):
    vtx = np.unique(surf.flatten())

    return vtx


def reindex_vtx(vtx, vtx_surf):
    vtx = np.intersect1d(vtx, vtx_surf)
    vtx_reindexed = copy.deepcopy(vtx)
    for i, v in enumerate(vtx):
        vtx_reindexed[i] = np.where(vtx_surf == v)[0]

    return vtx_reindexed


def reindex_surf(vtx_surf, surf):
    surf_reindexed = copy.deepcopy(surf)
    for i, t in enumerate(surf):
        surf_reindexed[i, 0] = np.where(vtx_surf == t[0])[0][0]
        surf_reindexed[i, 1] = np.where(vtx_surf == t[1])[0][0]
        surf_reindexed[i, 2] = np.where(vtx_surf == t[2])[0][0]

    return surf_reindexed


def write_surf_caroline(filename, surf):
    logger.info(f"Writing {filename}...")
    logger.info("Check you are using the correct write_surf function")

    with open(filename, "w") as fp:
        fp.write("{}\n".format(surf.shape[0]))
        for t in surf:
            fp.write("Tr {} {} {}\n".format(int(t[0]), int(t[1]), int(t[2])))


def write_pts_caroline(pts, filename):
    logger.info(f"Writing {filename}...")

    assert pts.shape[1] == 3
    with open(filename, "w") as fp:
        fp.write("{}\n".format(pts.shape[0]))
        for pnt in pts:
            fp.write("{0[0]} {0[1]} {0[2]}\n".format(pnt))


def write_elem_caroline(elem, tags, filename, el_type="Tt"):
    logger.info(f"Writing {filename}...")
    elem_shape_dic = {"Tt": 4, "Tr": 3, "Ln": 2}
    try:
        elem_shape = elem_shape_dic[el_type]
        assert elem.shape[1] == elem_shape
    except KeyError:
        error_msg = (
            f"element type not recognised. Accepted: {list(elem_shape_dic.keys())}"
        )
        logger.error(error_msg)
        raise Exception(error_msg)

    assert elem.shape[0] == tags.shape[0]

    with open(filename, "w") as fe:
        fe.write("{}\n".format(elem.shape[0]))
        for i, el in enumerate(elem):
            fe.write(el_type)
            for e in el:
                fe.write(" " + str(e))
            fe.write(" " + str(tags[i]))
            fe.write("\n")


def write_tets_ln(filename, elem, ln):
    logger.info(f"Writing {filename}...")

    with open(filename, "w") as fp:
        fp.write("{}\n".format(elem.shape[0] + ln.shape[0]))
        for el in elem:
            fp.write(
                "Tt {} {} {} {} {}\n".format(
                    int(el[0]), int(el[1]), int(el[2]), int(el[3]), int(el[4])
                )
            )
        for cn in ln:
            fp.write("Ln {} {} {}\n".format(int(cn[0]), int(cn[1]), int(cn[2])))


def write_tets(filename, elem):
    write_tets_ln(filename, elem, ln=np.empty((0, 3), dtype=int))


def write_lon(lon, filename):
    logger.info(f"Writing {filename}...")

    assert lon.shape[1] % 3 == 0
    with open(filename, "w") as fl:
        fl.write("{}\n".format(int(lon.shape[1] / 3)))
        for ll in lon:
            for i, l in enumerate(ll):
                if i == len(ll) - 1:
                    fl.write(str(l) + "\n")
                else:
                    fl.write(str(l) + " ")


def write_vtx(filename, vtx, init_row=2):
    logger.info(f"Writing {filename}...")
    with open(filename, "w") as fd:
        if init_row == 2:
            fd.write("{}\n".format(vtx.shape[0]))
            fd.write("intra\n")
            for v in vtx:
                fd.write("{}\n".format(int(v)))


def read_vtx(filename, init_row=2):
    logger.info(f"Reading {filename}...")

    return np.loadtxt(filename, dtype=int, skiprows=init_row)


def setup_sim(heartFolder, presimFolder, electrodes_paths_array):
    bcmd = BasicCommands()
    sims_folder = os.path.join(heartFolder, "sims_folder")
    bcmd.mymkdir(sims_folder)

    surf_sim_folder = os.path.join(presimFolder, "surfaces_simulation")
    surf_rings_folder = os.path.join(surf_sim_folder, "surfaces_rings")

    bcmd.mycp(
        os.path.join(presimFolder, "elem_dat_UVC_ek_combined.dat"),
        os.path.join(sims_folder, "pericardium_scale.dat"),
    )
    fnames = [
        (presimFolder, "epicardium_for_sim.surf"),
        (surf_sim_folder, "LA_endo.surf"),
        (surf_sim_folder, "LV_endo.surf"),
        (surf_sim_folder, "RA_endo.surf"),
        (surf_sim_folder, "RV_endo.surf"),
        (surf_rings_folder, "RPVs.surf"),
        (surf_rings_folder, "SVC.surf"),
    ]

    for folder, fname in fnames:
        bcmd.mycp(os.path.join(folder, fname), os.path.join(sims_folder, fname))

    for electrode in electrodes_paths_array:
        bcmd.mycp(electrode, os.path.join(sims_folder, os.path.basename(electrode)))


def carp_to_pyvista(meshname: str) -> pv.UnstructuredGrid:
    pts, elem = read_carp_mesh(meshname, elem_type="Tt", read_tags=False)

    tets = np.column_stack((np.ones((elem.shape[0],), dtype=int) * 4, elem)).flatten()
    cell_type = np.ones((elem.shape[0],), dtype=int) * vtk.VTK_TETRA

    plt_msh = pv.UnstructuredGrid(tets, cell_type, pts)

    return plt_msh
