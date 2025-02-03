# Create a similar script for Windows
WINDOWS_SETUP_FILE="CEMRG_HEARTBUILDER_SETUP.bat"

echo "Creating Windows environment setup script..."

# Write to the Windows setup file
cat <<EOL > $WINDOWS_SETUP_FILE
@echo off
REM Activate the conda environment
call conda activate cemrg-heartbuilder

REM Get the absolute path of the script's directory
set SCRIPT_DIR=%~dp0

REM Add the script directory to PYTHONPATH
set PYTHONPATH=%PYTHONPATH%;%SCRIPT_DIR%

echo Environment activated and PYTHONPATH set to %SCRIPT_DIR%.
EOL

# Make it clear to the user
echo "Windows setup complete. Run '$WINDOWS_SETUP_FILE' to activate the environment and set the PYTHONPATH."