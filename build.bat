@echo off
chcp 65001 >nul
title NetGo 打包工具
echo ══════════════════════════════════════════
echo   NetGo 一键打包脚本
echo ══════════════════════════════════════════
echo.

echo [1/3] 安装依赖...
pip install customtkinter pyinstaller -q
if errorlevel 1 (
    echo 依赖安装失败，请检查 Python 和 pip 是否正确安装
    pause
    exit /b 1
)
echo       依赖安装完成
echo.

echo [2/3] 正在打包 NetGo.exe ...

:: 自动检测 customtkinter 安装路径
for /f "tokens=2 delims= " %%i in ('pip show customtkinter ^| findstr "Location"') do set CTK_LOC=%%i
echo       customtkinter 路径: %CTK_LOC%\customtkinter

python -m PyInstaller --noconfirm --onefile --windowed ^
    --name "NetGo" ^
    --add-data "%CTK_LOC%\customtkinter;customtkinter/" ^
    --hidden-import customtkinter ^
    --hidden-import tkinter ^
    --uac-admin ^
    netgo.py

if errorlevel 1 (
    echo.
    echo 打包失败，尝试备用方式...
    python -m PyInstaller --noconfirm --onefile --windowed --name "NetGo" --hidden-import customtkinter --uac-admin netgo.py
    if errorlevel 1 (
        echo 打包失败，请检查错误信息
        pause
        exit /b 1
    )
)

echo.
echo [3/3] 打包完成！
echo.
echo ══════════════════════════════════════════
echo   NetGo.exe 已生成在 dist 文件夹中:
echo   %cd%\dist\NetGo.exe
echo ══════════════════════════════════════════
echo.
echo 可以将 dist\NetGo.exe 复制到任意位置运行。
echo 运行时会自动请求管理员权限。
echo.
pause
