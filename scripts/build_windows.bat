@echo off
cd /d %~dp0\..
call .venv\Scripts\activate
pyinstaller --noconfirm --windowed --name ModbusDataHub --add-data "README.md;." app.py
pause
