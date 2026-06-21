@echo off
chcp 65001 >nul
title Cài đặt Môi trường VideoTrans Agent
echo ========================================================
echo       TỰ ĐỘNG CÀI ĐẶT MÔI TRƯỜNG CHO VIDEOTRANS
echo ========================================================
echo.
echo Kịch bản này sẽ kiểm tra và cài đặt Python, FFmpeg và UV.
echo Vui lòng đảm bảo máy tính có kết nối Internet.
echo.
pause

echo.
echo [1/3] Đang kiểm tra Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Chưa cài đặt Python. Đang tiến hành tải và cài đặt Python 3.11 qua Winget...
    winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements
    echo [*] Vui lòng đóng cửa sổ này, mở lại và chạy lại file setup này để cập nhật biến môi trường (PATH) của Python!
    pause
    exit
) else (
    echo [OK] Đã tìm thấy Python.
)

echo.
echo [2/3] Đang kiểm tra FFmpeg...
ffmpeg -version >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Chưa cài đặt FFmpeg. Đang tiến hành tải và cài đặt FFmpeg qua Winget...
    winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements
    echo [*] Cài đặt FFmpeg hoàn tất.
) else (
    echo [OK] Đã tìm thấy FFmpeg.
)

echo.
echo [3/3] Đang kiểm tra công cụ UV (Trình quản lý thư viện)...
uv --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Chưa có UV. Đang tiến hành cài đặt UV qua pip...
    python -m pip install --upgrade pip
    python -m pip install uv
    echo [*] Cài đặt UV hoàn tất.
) else (
    echo [OK] Đã tìm thấy UV.
)

echo.
echo ========================================================
echo HOÀN TẤT! Máy tính đã sẵn sàng để chạy VideoTrans.
echo Bạn có thể nhấp đúp vào file start_agent_gui.bat để bắt đầu!
echo ========================================================
pause
