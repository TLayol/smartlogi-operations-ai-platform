@echo off
setlocal
title SmartLogi Portable Platform - Web + AI + Frontend
set "PY_CMD="
where python >nul 2>&1 && set "PY_CMD=python"
if "%PY_CMD%"=="" (
  where py >nul 2>&1 && set "PY_CMD=py -3"
)
if "%PY_CMD%"=="" (
  echo [ERROR] Khong tim thay Python ^>= 3.10 tren may nay. Vui long cai Python va thu lai.
  pause
  exit /b 1
)
%PY_CMD% "%~dp0start.py" %*
exit /b %ERRORLEVEL%
