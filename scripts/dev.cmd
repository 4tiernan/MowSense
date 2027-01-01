@echo off
rem Build the panel, then run the local Home Assistant: scripts\dev.cmd [run^|reset]
rem Set MOWSENSE_WSL_DISTRO if your WSL distribution is not named Ubuntu.
setlocal
cd /d "%~dp0.."
if not defined MOWSENSE_WSL_DISTRO set "MOWSENSE_WSL_DISTRO=Ubuntu"
if "%~1"=="reset" goto run
if not exist frontend\node_modules call npm --prefix frontend ci || exit /b 1
call npm --prefix frontend run --silent build || exit /b 1
:run
wsl -d %MOWSENSE_WSL_DISTRO% -- bash scripts/dev.sh %*
