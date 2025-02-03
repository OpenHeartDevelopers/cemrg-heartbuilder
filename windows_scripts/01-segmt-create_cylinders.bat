@echo off
setlocal enabledelayedexpansion

if "%~1"=="" (
    echo Insufficient arguments supplied >&2
    echo Usage: 01-segmt-create_cylinders.bat CASE_DIR >&2
    exit /b 1
)

REM Get the directory of the current script
set MY_DIR=%~dp0
set ROOT_DIR=%MY_DIR%\..\

set CASE_DIR=%~1
set BDIR=%CASE_DIR%\segmentations
set SCRIPTS_DIR=%ROOT_DIR%\cemrg_heartbuilder\segmentation\scripts

echo ROOT_DIR: %ROOT_DIR%
echo SCRIPTS_DIR: %SCRIPTS_DIR%
echo BDIR: %BDIR%

set SEGNAME=seg_corrected.nrrd
set POINTS=%BDIR%\points.json
set GEOMETRY=%CASE_DIR%\geometry.json

set LABELS=%BDIR%\custom_labels.json
set THICKNESS=%BDIR%\custom_thickness.json
set VEINCUT=%BDIR%\custom_vein_cutoff.json

echo ===== CREATE CYLINDERS ======
python %SCRIPTS_DIR%\1_create_cylinders.py %BDIR% --points-json %POINTS% --origin-spacing-json %GEOMETRY% -svc -ivc --seg-name %SEGNAME%

endlocal