@echo off
setlocal
python -B "%~dp0rework\mtp_fast.py"
exit /b %errorlevel%
