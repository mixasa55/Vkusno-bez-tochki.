@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "COMPOSE_PROJECT_NAME=recipes-demo"
docker compose stop || goto failed
popd
exit /b 0
:failed
popd
pause
exit /b 1
