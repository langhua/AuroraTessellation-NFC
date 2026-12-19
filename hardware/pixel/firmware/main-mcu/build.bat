@echo off
rem build.bat -- find MounRiver's RISC-V gcc, then run make
rem   output: build\main-mcu.hex / build\main-mcu.bin / build\main-mcu.map
setlocal

set "TC=F:\MounRiver\MounRiver_Studio2\resources\app\resources\win32\components\WCH\Toolchain\RISC-V Embedded GCC12\bin"
set "PFX=riscv-wch-elf-"
if exist "%TC%\%PFX%gcc.exe" goto found

set "TC=F:\MounRiver\MounRiver_Studio2\resources\app\resources\win32\components\WCH\Toolchain\RISC-V Embedded GCC15\bin"
set "PFX=riscv32-wch-elf-"
if exist "%TC%\%PFX%gcc.exe" goto found

echo [ERR] RISC-V gcc not found (MounRiver Studio 2).
echo       pass it by hand:  make TC_DIR="D:/xx/bin" PREFIX=riscv-wch-elf-
exit /b 1

:found
echo [OK] toolchain = "%TC%"  prefix = %PFX%
where make >nul 2>nul
if not errorlevel 1 goto havemake
for %%D in ("%TC%\..\..\..\..\..\others\Build_Tools\Make\bin") do set "MKBIN=%%~fD"
if exist "%MKBIN%\make.exe" goto addmake
for %%D in ("%TC%\..\..\..\..\..\..\others\Build_Tools\Make\bin") do set "MKBIN=%%~fD"
if exist "%MKBIN%\make.exe" goto addmake
echo [ERR] GNU make not found (not in PATH, not under MounRiver).
exit /b 1

:addmake
echo [OK] make = "%MKBIN%\make.exe"
set "PATH=%MKBIN%;%PATH%"

:havemake
make TC_DIR="%TC%" PREFIX=%PFX% %*
