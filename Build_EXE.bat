@echo off
setlocal
cd /d "%~dp0"
set "PATH=%ProgramFiles%\nodejs;%USERPROFILE%\.local\bin;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" py -3.12 -m venv .venv
if not exist "%PY%" goto failed
if not exist "%USERPROFILE%\.local\bin\uv.exe" (
 "%PY%" -m pip install -r packaging\requirements-build.txt
) else (
 "%USERPROFILE%\.local\bin\uv.exe" pip install --python "%PY%" -r packaging\requirements-build.txt
)
if errorlevel 1 goto failed
call npm.cmd --prefix desktop ci --no-audit --no-fund || goto failed
call npm.cmd --prefix desktop run build || goto failed
"%PY%" packaging\prepare.py || goto failed
set "ITACHI_DATA_HOME=%CD%\build\test-profile"
"%PY%" -m pytest -q || goto failed
"%PY%" -m PyInstaller --noconfirm --distpath EXE --workpath build\release ITACHI.spec || goto failed
"%PY%" packaging\release.py || goto failed
echo SUCCESS - See "%CD%\EXE"
if "%~1"=="" pause
exit /b 0
:failed
echo BUILD FAILED - Check Python 3.12 x64, npm, Inno Setup 6 and the errors above.
if "%~1"=="" pause
exit /b 1
