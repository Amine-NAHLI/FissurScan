@echo off
setlocal EnableExtensions EnableDelayedExpansion

REM Portable script: resolve project root relative to this .bat file (works on any PC)
pushd "%~dp0.."
set "PROJECT_ROOT=%CD%"
echo === FissurScan : Verification des dossiers et telechargement depuis Google Drive ===
echo Dossier projet : %PROJECT_ROOT%

REM Detect Python executable (prefer local venv if present, else PATH python, python3, or py -3)
REM Test execution to ignore Microsoft Store WindowsApps stub
set "PY_CMD="
for %%P in (
    "%PROJECT_ROOT%\.venv\Scripts\python.exe"
    "%PROJECT_ROOT%\venv\Scripts\python.exe"
    "python"
    "python3"
) do (
    if not defined PY_CMD (
        if exist %%P (
            %%P -c "import sys; assert sys.version_info >= (3, 8)" >nul 2>&1
            if !ERRORLEVEL!==0 set "PY_CMD=%%P"
        ) else (
            %%~P -c "import sys; assert sys.version_info >= (3, 8)" >nul 2>&1
            if !ERRORLEVEL!==0 set "PY_CMD=%%~P"
        )
    )
)
if not defined PY_CMD (
    py -3 -c "import sys; assert sys.version_info >= (3, 8)" >nul 2>&1
    if !ERRORLEVEL!==0 set "PY_CMD=py -3"
)

if not defined PY_CMD (
    echo [ERREUR] Python 3 introuvable. Installez Python 3.10+ puis relancez ce script.
    popd
    exit /b 1
)

REM Ensure gdown is installed for Google Drive downloads
%PY_CMD% -c "import gdown" >nul 2>&1
if !ERRORLEVEL! neq 0 (
    echo [INFO] Installation de gdown...
    %PY_CMD% -m pip install -q "gdown>=5.2,<6.0"
    if !ERRORLEVEL! neq 0 (
        echo [ERREUR] Impossible d'installer gdown. Verifiez votre connexion ou votre environnement Python.
        popd
        exit /b 1
    )
)

REM Pass optional CLI flags (ex: scripts\download_from_drive.bat --only models)
%PY_CMD% "%PROJECT_ROOT%\scripts\download_from_drive.py" %*
set "EXIT_CODE=!ERRORLEVEL!"

if !EXIT_CODE!==0 (
    echo.
    echo [OK] Operation terminee.
) else (
    echo.
    echo [ERREUR] Echec du script ^(code !EXIT_CODE!^).
)

popd
exit /b !EXIT_CODE!
