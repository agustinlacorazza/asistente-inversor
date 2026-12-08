@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
if exist "..\.venv\Scripts\python.exe" set "PY=..\.venv\Scripts\python.exe"
title Inversor
%PY% iniciar.py app
if errorlevel 1 pause
