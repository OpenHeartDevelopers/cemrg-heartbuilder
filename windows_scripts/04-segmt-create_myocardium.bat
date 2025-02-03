@echo off
setlocal enabledelayedexpansion

if "%~1"=="" (
    >&2 echo Insufficient arguments supplied
    >&2 echo Usage: %~nx0 CASE_DIR [--modify-label LABEL=VALUE ...]
    exit /b 1
)

REM Get the directory of the current script
set "MY_DIR=%~dp0"
set "ROOT_DIR=%MY_DIR%..\"

set "CASE_DIR=%~1"
shift
set "BDIR=%CASE_DIR%\segmentations"
set "SCRIPTS_DIR=%ROOT_DIR%\cemrg_heartbuilder\segmentation\scripts"

echo ROOT_DIR: %ROOT_DIR%
echo SCRIPTS_DIR: %SCRIPTS_DIR%
echo BDIR: %BDIR%

set "SEGNAME=seg_corrected.nrrd"
set "POINTS=%BDIR%\points.json"
set "GEOMETRY=%CASE_DIR%\geometry.json"

set "LABELS=%BDIR%\custom_labels.json"
set "THICKNESS=%BDIR%\custom_thickness.json"
set "VEINCUT=%BDIR%\custom_vein_cutoff.json"

echo ===== CREATE MYO ======
python %SCRIPTS_DIR%\4_create_myo.py %BDIR% --origin-spacing-json %GEOMETRY% --points-json %POINTS% --labels-file %LABELS% --thickness-file %THICKNESS% --vein-cutoff-file %VEINCUT% %*
