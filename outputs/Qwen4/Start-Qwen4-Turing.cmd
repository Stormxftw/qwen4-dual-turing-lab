@echo off
setlocal
python -B "%~dp0tuned.py"
exit /b %errorlevel%
