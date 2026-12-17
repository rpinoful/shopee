@echo off
setlocal
cd /d "%~dp0"
set "RADAR_CHECK=import sys; sys.exit(not sys.version_info >= (3, 10))"
py -3 -c "%RADAR_CHECK%" >nul 2>nul
if not errorlevel 1 (
    py -3 app.py %*
    goto done
)
call python -c "%RADAR_CHECK%" >nul 2>nul
if not errorlevel 1 (
    call python app.py %*
    goto done
)
for /f "delims=" %%P in ('dir /b /ad /o-n "%LocalAppData%\Programs\Python\Python*" 2^>nul') do (
    "%LocalAppData%\Programs\Python\%%P\python.exe" -c "%RADAR_CHECK%" >nul 2>nul
    if not errorlevel 1 (
        "%LocalAppData%\Programs\Python\%%P\python.exe" app.py %*
        goto done
    )
)
echo Python 3.10 ou superior nao foi encontrado.
pause
exit /b 1
:done
set "RADAR_EXIT=%errorlevel%"
if "%~1"=="" pause
exit /b %RADAR_EXIT%
