@echo off
setlocal
python -B "%~dp0preview.py"
if errorlevel 1 pause

