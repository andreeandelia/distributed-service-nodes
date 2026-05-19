@echo off
setlocal EnableExtensions

cd /d "%~dp0"

echo [INFO] Opresc nodurile distributed-service-nodes...

rem Inchide ferestrele pornite de start.bat folosind PID-urile salvate.
for %%N in (node-a node-b node-c) do (
    if exist ".run\%%N.pid" (
        set /p PID=<".run\%%N.pid"
        call :kill_window %%N
        del ".run\%%N.pid" >nul 2>&1
    )
)

rem Fallback: in caz ca PID-urile nu mai sunt valide, inchide ferestrele dupa titlu.
for %%N in (node-a node-b node-c) do (
    taskkill /F /T /FI "WINDOWTITLE eq DSN - %%N*" >nul 2>&1
)

rem Fallback suplimentar: opreste procesele care asculta pe porturile proiectului.
for %%P in (5001 5002 5003) do (
    for /f "tokens=5" %%A in ('netstat -ano -p tcp ^| findstr /R /C:":%%P .*LISTENING"') do (
        echo [INFO] Opresc procesul PID %%A de pe portul %%P...
        taskkill /F /T /PID %%A >nul 2>&1
    )
)

echo [OK] Ferestrele si procesele au fost oprite.
echo.
pause
exit /b 0

:kill_window
echo [INFO] Inchid fereastra pentru %~1...
taskkill /F /T /PID %PID% >nul 2>&1
exit /b 0