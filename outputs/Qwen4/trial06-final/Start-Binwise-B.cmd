@echo off
python -B "%~dp0preview.py" --B
if errorlevel 1 pause
