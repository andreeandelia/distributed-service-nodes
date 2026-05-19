@echo off
setlocal EnableExtensions

cd /d "%~dp0"

if not exist "src\main.py" (
    echo [ERROR] start.bat trebuie rulat din folderul principal al proiectului.
    echo         Folderul corect contine: src\main.py, configs\, README.md
    pause
    exit /b 1
)

call :resolve_python
if errorlevel 1 exit /b 1

if not exist ".run" mkdir ".run"

echo [INFO] Pornesc reteaua distributed-service-nodes...
echo [INFO] Comanda Python: %PY_CMD%
echo.

call :start_node node-c "configs\node-c.json" "configs\services-c.json"
timeout /t 1 /nobreak >nul

call :start_node node-b "configs\node-b.json" "configs\services-b.json"
timeout /t 1 /nobreak >nul

call :start_node node-a "configs\node-a.json" "configs\services-a.json"

echo.
echo [OK] Nodurile au fost pornite in 3 ferestre separate.
echo      Pentru demo, scrie comenzile in fereastra "DSN - node-a".
echo      Pentru oprire, ruleaza stop.bat.
echo.
pause
exit /b 0

:resolve_python
py -3 --version >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=py -3"
    exit /b 0
)

python --version >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=python"
    exit /b 0
)

echo [ERROR] Nu am gasit Python 3.
echo         Instaleaza Python 3 si bifeaza optiunea "Add Python to PATH".
pause
exit /b 1

:start_node
set "NODE=%~1"
set "NODE_CONFIG=%~2"
set "SERVICES_CONFIG=%~3"

echo [INFO] Pornesc %NODE%...

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$p = Start-Process cmd.exe -ArgumentList '/k title DSN - %NODE% && %PY_CMD% -m src.main --node-config %NODE_CONFIG% --services-config %SERVICES_CONFIG%' -WorkingDirectory '%CD%' -PassThru; $p.Id | Out-File -Encoding ascii '.run\%NODE%.pid'"

exit /b 0