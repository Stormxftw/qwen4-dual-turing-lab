@echo off
python -B "%~dp0preview.py" --Binwise
if errorlevel 1 pause
