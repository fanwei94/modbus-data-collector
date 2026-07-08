@echo off
cd /d %~dp0\..
python tools\modbus_device_simulator.py
pause
