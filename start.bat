@echo off
rem Start everything: Docker, Ollama, the document database, ShopLite and the website.
rem Double-click this file. It is safe to run it again. ShopLite always starts healthy.
setlocal
title ShopLite commands
cd /d "%~dp0"
set "PATH=%SystemRoot%\System32;%PATH%"
set "PY=.venv\Scripts\python.exe"
set "OLLAMA_API=http://127.0.0.1:11434/api/version"
set "SITE=http://localhost:8001"

if not exist "%PY%" (set "PROBLEM=The .venv folder is missing. Follow Setup in README.md first." & goto failed)
if not exist ".env" (set "PROBLEM=The .env file is missing. Copy .env.example to .env and set a password." & goto failed)
set "MODEL=qwen3:4b"
for /f "tokens=1,* delims==" %%a in ('findstr /b "LLM_MODEL=" .env') do set "MODEL=%%b"

echo [1/6] Docker
docker info >nul 2>&1
if not errorlevel 1 goto docker_ready
echo       Opening Docker Desktop. This can take a few minutes.
if not exist "%ProgramFiles%\Docker\Docker\Docker Desktop.exe" (set "PROBLEM=Docker Desktop was not found." & goto failed)
start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
for /l %%i in (1,1,80) do (
    docker info >nul 2>&1 && goto docker_ready
    call :pause_seconds 3
)
set "PROBLEM=Docker did not start. Open Docker Desktop and look for an error." & goto failed
:docker_ready

echo [2/6] Ollama
curl.exe -s -f -m 3 -o nul %OLLAMA_API%
if not errorlevel 1 goto ollama_ready
echo       Opening Ollama.
if not exist "%LOCALAPPDATA%\Programs\Ollama\ollama app.exe" (set "PROBLEM=Ollama was not found." & goto failed)
rem These two settings stop crashes on a small graphics card and save memory.
set "OLLAMA_FLASH_ATTENTION=0"
set "LLAMA_ARG_CACHE_RAM=0"
start "" "%LOCALAPPDATA%\Programs\Ollama\ollama app.exe"
for /l %%i in (1,1,30) do (
    curl.exe -s -f -m 3 -o nul %OLLAMA_API% && goto ollama_ready
    call :pause_seconds 2
)
set "PROBLEM=Ollama did not start. Open the Ollama app and try again." & goto failed
:ollama_ready
curl.exe -s -m 5 http://127.0.0.1:11434/api/tags | findstr /c:"\"%MODEL%\"" >nul
if errorlevel 1 (set "PROBLEM=The model is missing. Run: ollama pull %MODEL%" & goto failed)

echo [3/6] ShopLite
docker container inspect shoplite-control-plane >nul 2>&1
if errorlevel 1 (
    echo       First start: building the shop. This can take several minutes.
    "%PY%" -m shoplite.cluster up || (set "PROBLEM=ShopLite could not be built." & goto failed)
    goto shop_ready
)
docker start shoplite-control-plane >nul
for /l %%i in (1,1,60) do (
    kubectl --context kind-shoplite get --raw /readyz >nul 2>&1 && goto cluster_ready
    call :pause_seconds 2
)
set "PROBLEM=The ShopLite cluster did not start." & goto failed
:cluster_ready
"%PY%" -m shoplite.cluster reset >nul || (set "PROBLEM=ShopLite could not be reset." & goto failed)
:shop_ready

echo [4/6] Document database
docker compose up -d --wait knowledge-db >nul 2>&1
if errorlevel 1 (set "PROBLEM=The document database did not start. Run: docker compose up knowledge-db" & goto failed)

echo [5/6] Runbooks and incidents
"%PY%" -m app.store || (set "PROBLEM=The documents could not be indexed." & goto failed)

echo [6/6] Website
curl.exe -s -f -m 3 -o nul %SITE%/healthz
if not errorlevel 1 goto site_ready
start "Troubleshooter website - keep this window open" cmd /k ""%PY%" -m uvicorn app.main:app --port 8001"
for /l %%i in (1,1,30) do (
    curl.exe -s -f -m 3 -o nul %SITE%/healthz && goto site_ready
    call :pause_seconds 1
)
set "PROBLEM=The website did not start. Read the error in its window." & goto failed
:site_ready
start "" %SITE%

echo.
echo Everything is running.
echo   Troubleshooter  %SITE%
echo   ShopLite        http://localhost:8080
echo.
echo Type commands in this window:
echo   python -m faults list                      show the 15 faults
echo   python -m faults inject 1                  break the shop
echo   python -m shoplite.traffic --seconds 45    send customers, so errors reach the logs
echo   python -m faults reset                     repair the shop
echo.
echo To stop: close the website window, then quit Ollama and Docker Desktop.
echo.
endlocal
cmd /k .venv\Scripts\activate.bat
exit /b 0

:failed
echo.
echo STOPPED: %PROBLEM%
echo.
pause
exit /b 1

:pause_seconds
rem "timeout" fails when there is no keyboard, so wait with ping instead.
set /a PINGS=%1+1
ping -n %PINGS% 127.0.0.1 >nul
exit /b 0
