@echo off
setlocal
python -B "%~dp0fast.py"
exit /b %errorlevel%
