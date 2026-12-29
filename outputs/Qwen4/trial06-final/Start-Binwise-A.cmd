@echo off
python -B "%~dp0preview.py" --A
if errorlevel 1 pause
