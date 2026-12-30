@echo off
rem Пересборка exe: двойной клик или запуск из терминала.
cd /d "%~dp0"
python -m pip install pyinstaller --disable-pip-version-check
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
    --name "Droid Media Player" --icon app.ico ^
    --exclude-module PySide6.QtWebEngineCore ^
    --exclude-module PySide6.QtWebEngineWidgets ^
    --exclude-module PySide6.QtPdf ^
    --exclude-module PySide6.QtQuick ^
    --exclude-module PySide6.QtQml ^
    --exclude-module PySide6.QtMultimedia ^
    --exclude-module tkinter ^
    main.py
echo.
echo Готово: dist\Droid Media Player.exe
pause
