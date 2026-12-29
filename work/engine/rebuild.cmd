@echo off
setlocal
cd /d "%~dp0"
call "G:\VS\BuildTools2022\VC\Auxiliary\Build\vcvars64.bat" 10.0.17763.0 || exit /b 1
set "PATH=G:\HermesData\projects\runtime-bench\.venv\Scripts;%PATH%"
python -B patch.py %1 || exit /b 1
cmake --build local --target llama-server -j 5 >%1.log 2>&1 || exit /b 1
local\bin\llama-server.exe --version
