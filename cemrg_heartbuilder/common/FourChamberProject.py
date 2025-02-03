import os

class FourChamberProject:
    PROJECT_DIRECTORIES = {
        "heartFolder": "",
        "seg": "segmentations",
        "mesh": "meshing",
        "par": "parfiles",
        "presim": "pre_simulation",
        "uvc": "surfaces_uvc",
        "uvc_la": "surfaces_uvc_LA",
        "uvc_ra": "surfaces_uvc_RA",
        "uac": "atrial_fibres/UAC",
    }

    def __init__(self, heartFolder):
        self.heartFolder = heartFolder
        self.sdir = FourChamberProject.PROJECT_DIRECTORIES.copy()

    @classmethod
    def __init_subclass__(cls):
        for dir_name in cls.PROJECT_DIRECTORIES.keys():
            path_name = f"{dir_name}_path"

            # Getter for the directory (e.g., `seg`)
            def dir_getter(self, label=dir_name):
                return self.sdir[label]

            # Setter for the directory (e.g., `seg`)
            def dir_setter(self, value, label=dir_name):
                self.sdir[label] = value

            # Getter for the full path (e.g., `seg_path`)
            def path_getter(self, label=dir_name):
                return os.path.join(self.heartFolder, self.sdir[label])

            # Dynamically add the properties
            setattr(cls, dir_name, property(dir_getter, dir_setter))
            setattr(cls, path_name, property(path_getter))

    def print_directories(self):
        for name, path in self.sdir.items():
            print(f"{name}: {path}")
    
    def print_paths(self):
        for name, path in self.sdir.items():
            print(f"{name}_path: {os.path.join(self.heartFolder, path)}")

    def __getattr__(self, name):
        # Dynamic access to directories and paths
        if name in self.sdir:
            return self.sdir[name]
        elif name.endswith("_path"):
            base_name = name.replace("_path", "")
            if base_name in self.sdir:
                return os.path.join(self.heartFolder, self.sdir[base_name])
        raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")

    def __setattr__(self, name, value):
        # Handle dynamic setting of directories
        if name == "sdir" or name == "heartFolder":
            super().__setattr__(name, value)
        elif name in self.sdir:
            self.sdir[name] = value
        else:
            super().__setattr__(name, value)


# Testing the class
if __name__ == "__main__":
    import sys

    heartFolder = sys.argv[1]
    project = FourChamberProject(heartFolder)

    print("Heart Folder:", project.heartFolder)
    print("Segmentations (seg):", project.seg)
    print("Segmentations Path (seg_path):", project.seg_path)
    print("Mesh Path (mesh_path):", project.mesh_path)

    # Test setting a new value
    project.seg = "new_segmentations"
    print("Updated Segmentations (seg):", project.seg)
    print("Updated Segmentations Path (seg_path):", project.seg_path)

    project.print_directories()
    project.print_paths()
