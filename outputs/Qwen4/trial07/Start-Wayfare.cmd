@echo off
python -B "%~dp0preview.py" --Wayfare
if errorlevel 1 pause
