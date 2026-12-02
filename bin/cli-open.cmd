@echo off
setlocal
if "%~1"=="" (
    py -3 -I -B "%~dp0..\implementacion\supervisor" tui
) else (
    py -3 -I -B "%~dp0..\implementacion\supervisor" %*
)
exit /b %errorlevel%
