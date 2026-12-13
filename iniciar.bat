@echo off
title MiDeck
cd /d "%~dp0"

set "PY=python"
where py >nul 2>nul && set "PY=py -3"

if exist ".instalado" goto arrancar
echo.
echo  Instalando lo necesario, solo la primera vez...
echo.
%PY% -m pip install --upgrade -r requirements.txt
if errorlevel 1 goto error
echo ok> .instalado

:arrancar
echo.
echo  MiDeck en marcha. Deja esta ventana abierta. Para cerrar: Ctrl+C
echo.
%PY% servidor.py %*
pause
exit /b

:error
echo.
echo  Algo ha fallado al instalar. Copia el mensaje de arriba y pasamelo.
pause
