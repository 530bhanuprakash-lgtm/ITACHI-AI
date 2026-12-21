@echo off
setlocal
cd /d "%~dp0"
set "PATH=%CD%\.build-tools\dotnet;%ProgramFiles%\Git\bin;%ProgramFiles%\dotnet;%PATH%"
if not exist build mkdir build
bash native/scripts/get-models.sh small || goto failed
set "PY=python"
if exist .venv\Scripts\python.exe set "PY=.venv\Scripts\python.exe"
"%PY%" packaging\native.py || goto failed
echo ITACHI ready in EXE
if "%~1"=="" pause
exit /b 0
:failed
echo Build failed. Check .NET 10 SDK, Git for Windows, Python 3.12 and Inno Setup 6.
if "%~1"=="" pause
exit /b 1
