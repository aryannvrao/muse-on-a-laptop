@echo off
set "NoDefaultCurrentDirectoryInExePath="
call "C:\Program Files (x86)\Intel\oneAPI\setvars.bat" intel64 --force >nul 2>&1
set "VSC=C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake"
set "PATH=%VSC%\CMake\bin;%VSC%\Ninja;%PATH%"
cmake --build "%~dp0sycl" -j 12 --target llama-server llama-bench llama-quantize llama-imatrix llama-perplexity > "%~dp0make2.log" 2>&1
