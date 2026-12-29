@echo off
setlocal
python -B "%~dp0engine\serve.py"
exit /b %errorlevel%
