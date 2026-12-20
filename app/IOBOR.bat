@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
title IOBOR AI

rem ---- Python bul (3.10-3.13)
set "PY="
for %%V in (3.12 3.11 3.13 3.10) do if not defined PY (py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V")
if not defined PY (python -c "import sys;sys.exit(0 if (3,10)<=sys.version_info[:2]<=(3,13) else 1)" >nul 2>&1 && set "PY=python")
for %%P in (
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
    "C:\Python312\python.exe"
    "C:\Program Files\Python312\python.exe"
) do if not defined PY if exist %%P (
    %%P -c "import sys" >nul 2>&1 && set PY=%%P
)
if defined PY goto venv

rem ---- Python yoksa kendisi kursun
echo Python 3.12 not found, installing...
winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements >nul 2>&1
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if defined PY goto venv

echo winget not found, downloading Python 3.12...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; $u='https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe'; $o=\"$env:TEMP\py312.exe\"; Invoke-WebRequest -Uri $u -OutFile $o; Start-Process -FilePath $o -ArgumentList '/quiet','InstallAllUsers=0','PrependPath=1','Include_test=0' -Wait; Remove-Item $o -ErrorAction SilentlyContinue } catch { exit 1 }"
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY goto nopy

:venv
rem ---- Bozuk / baska bilgisayardan kopyalanmis .venv'i yenile
if exist ".venv\Scripts\python.exe" (".venv\Scripts\python.exe" -m pip --version >nul 2>&1 || rmdir /s /q ".venv")
if not exist ".venv\Scripts\python.exe" (
    echo Preparing environment...
    %PY% -m venv .venv || goto hata
)
rem Runs in THIS window (single terminal). Ctrl+C is handled inside IOBOR AI.
".venv\Scripts\python.exe" iobor.py %*
exit /b %errorlevel%

:nopy
echo Python could not be installed. Install Python 3.12 from python.org and tick "Add Python to PATH".
echo.
echo Press any key to close...
pause >nul
exit /b 1

:hata
echo Could not create the environment.
echo.
echo Press any key to close...
pause >nul
exit /b 1
