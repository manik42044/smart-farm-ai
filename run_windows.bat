@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ========================================
echo SMART FARM AI - FARM ADVISORY
echo ========================================
echo.

set "PYTHON_EXE=%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe"
if not exist "%PYTHON_EXE%" set "PYTHON_EXE=python"
"%PYTHON_EXE%" --version >nul 2>&1
if errorlevel 1 goto PYTHON_ERROR

if not exist ".venv\Scripts\python.exe" goto CREATE_ENV
".venv\Scripts\python.exe" -m pip --version >nul 2>&1
if errorlevel 1 goto REBUILD_ENV
".venv\Scripts\python.exe" -c "import pandas, numpy, sklearn, streamlit, joblib, requests" >nul 2>&1
if errorlevel 1 goto INSTALL_DEPS
goto DATA_STEP

:REBUILD_ENV
echo The existing virtual environment is damaged. Recreating it...
rmdir /s /q ".venv"
if exist ".venv" goto ENV_ERROR

:CREATE_ENV
echo Creating the project virtual environment...
"%PYTHON_EXE%" -m venv .venv
if errorlevel 1 goto ENV_ERROR
".venv\Scripts\python.exe" -m ensurepip --upgrade
if errorlevel 1 goto PIP_ERROR

:INSTALL_DEPS
echo Installing required project libraries...
".venv\Scripts\python.exe" -m pip install --no-warn-script-location -r requirements.txt
if errorlevel 1 goto INSTALL_ERROR
".venv\Scripts\python.exe" -c "import pandas, numpy, sklearn, streamlit, joblib, requests"
if errorlevel 1 goto INSTALL_ERROR

echo Dependencies are ready.

:DATA_STEP
echo.
echo Downloading and validating the original crop recommendation dataset...
".venv\Scripts\python.exe" download_crop_data.py
if errorlevel 1 goto CROP_DATA_ERROR

echo.
echo Training the nutrient-based crop recommendation model...
".venv\Scripts\python.exe" -c "from smartfarm import crop; b=crop.get_bundle(); m=b['metrics']; print('Nutrient crop model ready:', m['rows'], 'records,', m['crops'], 'crops; held-out accuracy', round(m['accuracy']*100,1), 'percent; macro-F1', round(m['f1_macro']*100,1), 'percent.')"
if errorlevel 1 goto CROP_TRAIN_ERROR

echo.
echo Checking the India district-level crop dataset...
".venv\Scripts\python.exe" download_data.py
if errorlevel 1 goto DATA_ERROR

echo.
echo Preparing the district crop model. First training may take a few minutes...
".venv\Scripts\python.exe" -c "from smartfarm import district_crop; b=district_crop.get_bundle(); m=b['metrics']; print('District crop model ready:', m['rows'], 'records,', m['crops'], 'crop classes; district-grouped macro-F1', round(m['group_cv_macro_f1_mean']*100,1), 'percent.')"
if errorlevel 1 goto TRAIN_ERROR

echo.
echo Running project validation tests...
".venv\Scripts\python.exe" -m unittest discover -s tests
if errorlevel 1 goto TEST_ERROR

echo.
echo Starting Smart Farm AI...
".venv\Scripts\python.exe" -m streamlit run app.py
if errorlevel 1 goto APP_ERROR
exit /b 0

:PYTHON_ERROR
echo Python was not found. Install Python 3.11 or newer and try again.
pause
exit /b 1
:ENV_ERROR
echo Could not create the virtual environment. Close Python and VS Code, then retry.
pause
exit /b 1
:PIP_ERROR
echo Could not prepare pip. Delete the .venv folder and run this file again.
pause
exit /b 1
:INSTALL_ERROR
echo Dependency installation failed. Check the internet connection and the error above.
pause
exit /b 1
:DATA_ERROR
echo District dataset download or validation failed. Check the internet connection and retry.
pause
exit /b 1
:CROP_DATA_ERROR
echo The authentic crop dataset could not be downloaded or validated. Check internet access and retry.
pause
exit /b 1
:CROP_TRAIN_ERROR
echo Nutrient-based crop model training failed. See the Python error above.
pause
exit /b 1
:TRAIN_ERROR
echo District crop model training failed. See the Python error above.
pause
exit /b 1
:TEST_ERROR
echo A project validation test failed. Review the test output before using the app.
pause
exit /b 1
:APP_ERROR
echo Streamlit stopped with an error. See the messages above.
pause
exit /b 1
