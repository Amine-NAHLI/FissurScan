@echo off
setlocal EnableExtensions EnableDelayedExpansion

chcp 65001 >nul 2>&1
set "PYTHONUTF8=1"

pushd "%~dp0..\.."
set "PROJECT_ROOT=%CD%"
set "SCRIPT_PATH=%~dp0build_fictif_data.py"

echo === FissurScan : Generation / Verification des donnees fictives ^(C12, F5^) ===
echo Dossier projet : %PROJECT_ROOT%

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
    echo [ERREUR] Python 3.8+ introuvable sur ce PC.
    popd
    exit /b 1
)

%PY_CMD% "%SCRIPT_PATH%" %*
set "EXIT_CODE=!ERRORLEVEL!"
popd
exit /b !EXIT_CODE!
