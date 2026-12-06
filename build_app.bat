@echo off
title SnapCode EXE Builder
cd /d "%~dp0"

echo [1/3] Installing required Python libraries...
python -m pip install --upgrade google-genai pillow pynput pyperclip pyinstaller

echo [2/3] Compiling SnapCode.exe...
python -m PyInstaller --onefile --windowed --name SnapCode snap_code.py

echo [3/3] Cleaning up temporary build files...
move /y dist\SnapCode.exe .\SnapCode.exe >nul
rmdir /s /q build dist __pycache__ 2>nul
del /q SnapCode.spec 2>nul

echo.
echo ====================================================
echo  DONE! SnapCode.exe has been created in this folder.
echo  1. Paste your Gemini API key into config.txt
echo  2. Double-click SnapCode.exe to run in background
echo  3. Press Ctrl + Alt + Z to capture screen
echo  4. Check snapcode.log if anything goes wrong!
echo ====================================================
pause
