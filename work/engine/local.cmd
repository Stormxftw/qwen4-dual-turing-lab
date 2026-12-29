@echo off
setlocal
cd /d "%~dp0"
call "G:\VS\BuildTools2022\VC\Auxiliary\Build\vcvars64.bat" 10.0.17763.0 || exit /b 1
set "PATH=G:\HermesData\projects\runtime-bench\.venv\Scripts;%PATH%"
cmake -S llama.cpp-7635c1fd4 -B local -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_BACKEND_DL=ON -DGGML_NATIVE=OFF -DGGML_CUDA=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_SERVER=ON -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_OPENSSL=OFF -DGGML_CCACHE=OFF -DBUILD_SHARED_LIBS=ON -DLLAMA_BUILD_NUMBER=13743 -DLLAMA_BUILD_COMMIT=7635c1fd4 >local-config.log 2>&1 || exit /b 1
cmake --build local --target llama-server -j 6 >local-build.log 2>&1 || exit /b 1
for %%f in (ggml-cuda.dll cublas64_12.dll cublasLt64_12.dll cudart64_12.dll) do copy /y "..\runtime\b13743-cuda12.4\%%f" local\bin\ >nul || exit /b 1
local\bin\llama-server.exe --version

