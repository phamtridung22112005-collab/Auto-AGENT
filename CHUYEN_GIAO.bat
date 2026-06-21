@echo off
chcp 65001 >nul
title Dong goi Tool VideoTrans de chuyen giao
echo ========================================================
echo     DONG GOI TOOL VIDEOTRANS DE CHUYEN GIAO
echo ========================================================
echo.
echo Script nay se tao folder "CHUYEN_GIAO" chua cac file
echo can thiet de gui cho nguoi khac.
echo.
echo SE BO QUA: .venv, models, tmp, logs, output, __pycache__
echo (Giam kich thuoc tu ~10GB xuong con ~200MB)
echo.
pause

:: Fix trailing backslash issue with paths containing spaces
set "SRC=%~dp0"
if "%SRC:~-1%"=="\" set "SRC=%SRC:~0,-1%"

set "DST=%SRC%\CHUYEN_GIAO\pyvideotrans"

echo.
echo [1/4] Tao folder dich...
if exist "%SRC%\CHUYEN_GIAO" (
    echo   Xoa folder CHUYEN_GIAO cu...
    rmdir /s /q "%SRC%\CHUYEN_GIAO"
)
mkdir "%DST%"

echo [2/4] Copy source code...
echo   Dang copy, vui long cho...
robocopy "%SRC%" "%DST%" /E ^
    /XD ".venv" "models" "tmp" "logs" "output" "__pycache__" ".git" ".github" "CHUYEN_GIAO" "f5-tts" "tests" ^
    /XF "*.pyc" "uv.lock" "check_cuda*.py"

echo.
echo [3/4] Tao cac folder can thiet (rong)...
if not exist "%DST%\models" mkdir "%DST%\models"
if not exist "%DST%\output" mkdir "%DST%\output"
if not exist "%DST%\tmp" mkdir "%DST%\tmp"
if not exist "%DST%\logs" mkdir "%DST%\logs"

echo [4/4] Kiem tra ket qua...
dir "%DST%" /b
echo.
echo ========================================================
echo  HOAN TAT! Folder CHUYEN_GIAO da duoc tao tai:
echo  %SRC%\CHUYEN_GIAO\
echo.
echo  Hay nen (zip) folder "CHUYEN_GIAO" va gui cho ban.
echo  Ban nhan chi can chay SETUP_1CLICK.bat de cai dat.
echo ========================================================
echo.
pause
