@echo off
title Legend of Presos - Servidor Local
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo.
  echo  [ERROR] No se encontro Node.js en este equipo.
  echo  Descargalo gratis desde https://nodejs.org y vuelve a abrir JUGAR.bat
  echo.
  pause
  exit /b 1
)
set "PG_PORT=3000"
powershell -NoProfile -Command "try { (New-Object Net.Sockets.TcpClient('127.0.0.1', 3000)).Close(); exit 0 } catch { exit 1 }"
if %errorlevel%==0 set "PG_PORT=3001"
set "PORT=%PG_PORT%"
echo.
echo  ============================================================
echo   LEGEND OF PRESOS - El Escape de Puente Grande (Consolidado)
echo  ============================================================
echo   Iniciando servidor local en http://localhost:%PG_PORT% ...
echo   Cierra esta ventana cuando termines de jugar.
echo  ============================================================
echo.
start "" cmd /c "timeout /t 1 /nobreak >nul && start http://localhost:%PG_PORT%"
node server.mjs
pause
