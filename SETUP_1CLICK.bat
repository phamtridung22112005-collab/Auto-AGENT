@echo off
chcp 65001 >nul
title Cài đặt đầy đủ VideoTrans Agent (1-click)
color 0A

echo.
echo  ╔══════════════════════════════════════════════════════╗
echo  ║    CÀI ĐẶT TỰ ĐỘNG VIDEOTRANS AGENT               ║
echo  ║    Tool Dịch Video Tự Động (Hỗ trợ GPU NVIDIA)     ║
echo  ╚══════════════════════════════════════════════════════╝
echo.
echo  Script này sẽ tự động:
echo    [1] Kiểm tra + cài Python 3.10/3.11
echo    [2] Kiểm tra + cài FFmpeg
echo    [3] Cài UV (trình quản lý thư viện)
echo    [4] Tạo môi trường ảo (.venv) + cài thư viện
echo    [5] Cài PyTorch với CUDA (GPU NVIDIA)
echo.
echo  YÊU CẦU: Máy phải có kết nối Internet!
echo  THỜI GIAN: Khoảng 15-30 phút (tùy mạng)
echo.
pause

:: Set working directory
pushd "%~dp0"

:: ── Step 1: Python ──
echo.
echo ════════════════════════════════════════
echo  [1/5] KIỂM TRA PYTHON...
echo ════════════════════════════════════════
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  [!] Chưa có Python. Đang cài Python 3.11...
    winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements
    if %errorlevel% neq 0 (
        echo  [!] Winget lỗi. Thử cách khác...
        echo  [!] Vui lòng tải Python 3.11 từ: https://www.python.org/downloads/
        echo  [!] KHI CÀI: TICK vào "Add Python to PATH" !!!
        pause
        exit /b 1
    )
    echo.
    echo  [*] Đã cài Python. HÃY ĐÓNG CỬA SỔ NÀY, mở lại CMD và chạy lại script!
    pause
    exit /b 0
) else (
    for /f "tokens=*" %%v in ('python --version 2^>^&1') do echo  [OK] %%v
)

:: ── Step 2: FFmpeg ──
echo.
echo ════════════════════════════════════════
echo  [2/5] KIỂM TRA FFMPEG...
echo ════════════════════════════════════════

:: Check if ffmpeg folder exists locally first
if exist "ffmpeg\ffmpeg.exe" (
    echo  [OK] FFmpeg có sẵn trong folder ffmpeg\
    goto :skip_ffmpeg
)

ffmpeg -version >nul 2>&1
if %errorlevel% neq 0 (
    echo  [!] Chưa có FFmpeg. Đang cài qua Winget...
    winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements
    if %errorlevel% neq 0 (
        echo  [!] Winget lỗi. Vui lòng tải FFmpeg từ: https://www.gyan.dev/ffmpeg/builds/
        echo  [!] Giải nén và thêm vào PATH hoặc copy vào folder ffmpeg\
    ) else (
        echo  [OK] FFmpeg đã cài xong.
    )
) else (
    echo  [OK] FFmpeg đã có sẵn.
)
:skip_ffmpeg

:: ── Step 3: UV ──
echo.
echo ════════════════════════════════════════
echo  [3/5] KIỂM TRA UV (Trình quản lý thư viện)...
echo ════════════════════════════════════════
uv --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  [!] Chưa có UV. Đang cài...
    python -m pip install --upgrade pip
    python -m pip install uv
    echo  [OK] UV đã cài xong.
) else (
    for /f "tokens=*" %%v in ('uv --version 2^>^&1') do echo  [OK] %%v
)

:: ── Step 4: Create venv + install dependencies ──
echo.
echo ════════════════════════════════════════
echo  [4/5] TẠO MÔI TRƯỜNG ẢO + CÀI THƯ VIỆN...
echo  (Bước này mất 10-20 phút, xin kiên nhẫn)
echo ════════════════════════════════════════

if not exist ".venv" (
    echo  Tạo môi trường ảo .venv...
    uv venv --python 3.10
)

echo  Cài đặt thư viện (bao gồm PyTorch CUDA)...
uv sync --extra agent
if %errorlevel% neq 0 (
    echo.
    echo  [!] CÀI THƯ VIỆN BỊ LỖI!
    echo  Thử lại với: uv sync --extra agent
    echo  Hoặc kiểm tra kết nối mạng.
    pause
    exit /b 1
)
echo  [OK] Thư viện đã cài xong!

:: ── Step 5: Verify CUDA ──
echo.
echo ════════════════════════════════════════
echo  [5/5] KIỂM TRA GPU / CUDA...
echo ════════════════════════════════════════

:: Create a quick CUDA check script
echo import torch > _check_gpu.py
echo print("PyTorch:", torch.__version__) >> _check_gpu.py
echo print("CUDA:", torch.cuda.is_available()) >> _check_gpu.py
echo if torch.cuda.is_available(): >> _check_gpu.py
echo     print("GPU:", torch.cuda.get_device_name(0)) >> _check_gpu.py
echo     f,t = torch.cuda.mem_get_info(0) >> _check_gpu.py
echo     print(f"VRAM: {f/1024**3:.1f}GB free / {t/1024**3:.1f}GB total") >> _check_gpu.py
echo else: >> _check_gpu.py
echo     print("KHONG TIM THAY GPU! Tool se chay tren CPU (cham hon).") >> _check_gpu.py

uv run _check_gpu.py
del _check_gpu.py

:: ── Create directories ──
if not exist "models" mkdir models
if not exist "output" mkdir output
if not exist "tmp" mkdir tmp
if not exist "tmp\jobs" mkdir "tmp\jobs"
if not exist "logs" mkdir logs

echo.
echo  ╔══════════════════════════════════════════════════════╗
echo  ║                                                      ║
echo  ║   ✅ CÀI ĐẶT HOÀN TẤT!                             ║
echo  ║                                                      ║
echo  ║   Để chạy tool, nhấp đúp vào:                       ║
echo  ║   👉 start_agent_gui.bat                             ║
echo  ║                                                      ║
echo  ║   Lần đầu chạy ASR sẽ tự tải model (~3GB).          ║
echo  ║   Xin kiên nhẫn chờ!                                 ║
echo  ║                                                      ║
echo  ╚══════════════════════════════════════════════════════╝
echo.
popd
pause
