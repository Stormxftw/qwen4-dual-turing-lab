@echo off
python -B "%~dp0preview.py" --Pi
if errorlevel 1 pause
