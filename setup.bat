@echo off
setlocal
cd /d "%~dp0"

set "PY="
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if defined PY goto install
where python >nul 2>nul
if not errorlevel 1 set "PY=python"
if defined PY goto install
echo Python 3 was not found. Install it from https://www.python.org/downloads/
pause
exit /b 1

:install
echo Step 1 of 2: installing the video player and downloader...
%PY% -m pip install --upgrade -r requirements.txt
if errorlevel 1 echo [!] Installation failed. Check the internet connection and the message above.

echo.
echo Step 2 of 2: preparing the videos in the media folder...
%PY% media_manager.py
if errorlevel 1 echo [!] Some videos were not downloaded. See the messages above.

echo.
pause
endlocal
