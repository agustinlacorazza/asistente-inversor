@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Inversor - accesos directos
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if exist "..\.venv\Scripts\python.exe" set "PY=..\.venv\Scripts\python.exe"
if not defined PY goto sinpython
%PY% Inversor.pyw --instalar
pause
exit /b

:sinpython
echo No se encontró Python. Instálalo desde https://www.python.org/downloads/
echo marcando la opción "Add python.exe to PATH" y vuelve a abrir este archivo.
pause
exit /b 1
