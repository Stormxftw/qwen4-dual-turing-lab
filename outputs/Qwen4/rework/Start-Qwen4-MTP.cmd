@echo off
setlocal
python -B "%~dp0mtp_fast.py"
exit /b %errorlevel%
