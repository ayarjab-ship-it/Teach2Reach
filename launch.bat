@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if not errorlevel 1 (
    py -3 app.py
    goto done
)
where python >nul 2>nul
if not errorlevel 1 (
    python app.py
    goto done
)
echo Python 3 was not found.
echo Install it from https://www.python.org/downloads/
echo and tick "Add python.exe to PATH" during setup.
pause
exit /b 1

:done
if errorlevel 1 (
    echo.
    echo The application stopped with an error. Read the message above.
    pause
    exit /b 1
)
endlocal
