@echo off
rem build.bat -- 找 MounRiver Studio 2 自带的 RISC-V gcc，然后 make
rem 产物: build\min-bringup.hex  (WCH-LinkUtility 直接烧这个)
setlocal

set "TC=F:\MounRiver\MounRiver_Studio2\resources\app\resources\win32\components\WCH\Toolchain\RISC-V Embedded GCC12\bin"
set "PFX=riscv-wch-elf-"
if exist "%TC%\%PFX%gcc.exe" goto found

set "TC=F:\MounRiver\MounRiver_Studio2\resources\app\resources\win32\components\WCH\Toolchain\RISC-V Embedded GCC15\bin"
set "PFX=riscv32-wch-elf-"
if exist "%TC%\%PFX%gcc.exe" goto found

echo [ERR] 找不到 MounRiver 的 RISC-V gcc。
echo       请手动指定: make TC_DIR="D:/xx/bin" PREFIX=riscv-wch-elf-
exit /b 1

:found
echo [OK] toolchain = "%TC%"  prefix = %PFX%
where make >nul 2>nul
if not errorlevel 1 goto havemake
rem ★ 2026-11-26：MounRiver Studio 2 **自带** GNU make（`...\win32\others\Build_Tools\Make\bin`）
rem   ⇒ 不必另外装 ✗。TC 往上 5 层就是 `win32`（bin → GCC1x → Toolchain → WCH → components → win32）
for %%D in ("%TC%\..\..\..\..\..\others\Build_Tools\Make\bin") do set "MKBIN=%%~fD"
if exist "%MKBIN%\make.exe" goto addmake
for %%D in ("%TC%\..\..\..\..\..\..\others\Build_Tools\Make\bin") do set "MKBIN=%%~fD"
if exist "%MKBIN%\make.exe" goto addmake
echo [ERR] 找不到 make（GNU make）：PATH 里没有，MounRiver 目录里也没找到。
echo       请手动指定 PATH，例如: set "PATH=D:\MounRiver\...\Build_Tools\Make\bin;%PATH%"
exit /b 1

:addmake
echo [OK] make = "%MKBIN%\make.exe"（MounRiver 自带）
set "PATH=%MKBIN%;%PATH%"

:havemake
rem 无参数 = 只编正常固件；写 probes = 连五个探针一起编（build\min-bringup-probe4.hex / -stream.hex 等）
make TC_DIR="%TC%" PREFIX=%PFX% %*
