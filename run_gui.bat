@echo off
rem Start the RafiStruct interface on Windows (installs the required libraries the first time).
cd /d "%~dp0"
python -c "import rafistruct, PySide6, pyvistaqt, openpyxl" 2>nul || python -m pip install -e .[gui]
python -m rafistruct.gui %*
