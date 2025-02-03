@echo off
setlocal enabledelayedexpansion

if "%~1"=="" (
    >&2 echo Insufficient arguments supplied
    >&2 echo Usage: 06-segmt-clean_segmentation.bat CASE_DIR 
    exit /b 1
)

rem Get the directory of the current script
set "MY_DIR=%~dp0"
set "ROOT_DIR=%MY_DIR%..\"

set "CASE_DIR=%~1"
set "BDIR=%CASE_DIR%\segmentations"
set "SCRIPTS_DIR=%ROOT_DIR%\cemrg_heartbuilder\segmentation\scripts"

echo ROOT_DIR: %ROOT_DIR%
echo SCRIPTS_DIR: %SCRIPTS_DIR%
echo BDIR: %BDIR%

set "POINTS=%BDIR%\points.json"
set "GEOMETRY=%CASE_DIR%\geometry.json"

set "LABELS=%BDIR%\custom_labels.json"
set "THICKNESS=%BDIR%\custom_thickness.json"
set "VEINCUT=%BDIR%\custom_vein_cutoff.json"

echo ===== CLEAN SEGMENTATION ======
python %SCRIPTS_DIR%\6_clean_seg.py %BDIR% --points-json %POINTS% --origin-spacing-json %GEOMETRY% --labels-file %LABELS% --thickness-file %THICKNESS%

rem check if there is a second argument called 'move'
if "%~2"=="move" (
    echo ===== MOVE SEGMENTATION ======
    move /Y %BDIR%\seg_s5.nrrd %CASE_DIR%\meshing\seg_final.nrrd
)