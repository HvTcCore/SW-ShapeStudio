@echo off
setlocal
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --onefile --windowed --name ShapeStudio --version-file version_info.txt --add-data "index.html;." --add-data "style.css;." --add-data "app.js;." --add-data "lang.js;." studio.py
if errorlevel 1 exit /b 1
start "" /wait "dist\ShapeStudio.exe" --self-test
if errorlevel 1 exit /b 1
echo Ready: %CD%\dist\ShapeStudio.exe
