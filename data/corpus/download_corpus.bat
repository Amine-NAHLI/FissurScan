@echo off
setlocal EnableExtensions EnableDelayedExpansion

REM Script portable : fonctionne sur n'importe quel PC Windows apres git clone
chcp 65001 >nul 2>&1
set "PYTHONUTF8=1"

pushd "%~dp0..\.."
set "PROJECT_ROOT=%CD%"
set "CORPUS_SCRIPT=%~dp0download_corpus.py"

echo === FissurScan : Telechargement du Corpus PDF RAG ^(C6 ^>= 20 docs^) ===
echo Dossier projet : %PROJECT_ROOT%

REM Detection fiable de Python (venv local, python PATH, py -3, python3)
REM On teste reellement l'execution pour ignorer l'alias Microsoft Store WindowsApps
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
    echo Installez Python depuis https://www.python.org/downloads/ ^(cochez "Add to PATH"^) puis relancez.
    popd
    exit /b 1
)

%PY_CMD% "%CORPUS_SCRIPT%" %*
set "EXIT_CODE=!ERRORLEVEL!"

if "!EXIT_CODE!"=="0" (
    echo.
    echo [OK] Operation corpus RAG terminee.
) else (
    echo.
    echo [ERREUR] Le telechargement du corpus a rencontre un probleme ^(code !EXIT_CODE!^).
)

popd
exit /b !EXIT_CODE!
