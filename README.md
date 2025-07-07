# CEMRG HeartBuilder
CEMRG HeartBuilder is a comprehensive Python-based toolkit designed to streamline the creation of personalized whole-heart models, 
including segmentation handling, meshing, and model post-processing. 
It integrates external libraries and command-line tools for efficient and reproducible workflows in cardiac modeling.

Key features:

+ Modular pipelines for segmentation, meshing, and model creation.
+ Seamless integration with external tools using a robust command-runner.
+ Fully customizable environment setup via Conda and Poetry.
+ Optimized for research applications in cardiac biomechanics and personalized medicine.
+ 
## Installation

### Using Conda and Poetry
```bash
conda create -n cemrg-heartbuilder python=3.10 -y
conda activate cemrg-heartbuilder
```
> Optional, if you do not have poetry installed, then run `conda install poetry -c conda-forge` 


Finish by running... 
```bash
poetry config virtualenvs.create false --local 

poetry install
```

### Using pip
```bash
pip install -r requirements.txt
```

## Quick Guide
Run the different numbered scripts in the `shell_scripts` folder. 

:)