@echo off
REM Arranca Crosshair Overlay. Crea el entorno virtual la primera vez.
cd /d "%~dp0"

if not exist ".venv\" (
    echo Creando entorno virtual e instalando dependencias...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt
) else (
    call .venv\Scripts\activate.bat
)

REM pythonw = sin ventana de consola
start "" pythonw main.py
