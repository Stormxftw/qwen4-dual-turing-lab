@echo off
python -B "%~dp0preview.py" --Oppi
if errorlevel 1 pause
