@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "COMPOSE_PROJECT_NAME=recipes-demo"
docker info >nul 2>&1 || goto offline
docker compose version || goto offline
echo [1/3] Building Vkusno. Internet is required on the first run.
docker compose build api frontend || goto failed
echo [2/3] Waiting for local services...
docker compose up -d --no-build --wait --wait-timeout 180 || goto failed
echo [3/3] Refreshing sample prices...
docker compose exec -T api python scripts/seed.py --prices || goto failed
echo Vkusno is ready at http://localhost:3001/
if not defined VKUSNO_NO_OPEN start "" "http://localhost:3001/"
popd
exit /b 0
:offline
echo Start Docker Desktop with Linux containers and Docker Compose v2.
goto end
:failed
echo Check Docker, the internet connection and ports 3001, 8080, 5432, 15672.
docker compose ps
:end
popd
pause
exit /b 1
