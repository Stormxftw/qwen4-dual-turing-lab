@echo off
setlocal
python -B "%~dp0baseline.py" serve
exit /b %errorlevel%
