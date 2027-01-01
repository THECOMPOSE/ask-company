@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.10 or newer from python.org first.
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe py -3 -m venv .venv
if errorlevel 1 goto fail
if not exist .env copy .env.example .env >nul
echo Backend and web dashboard require no additional packages.
set /p desktop="Install native Windows desktop support? [Y/n] "
if /i not "%desktop%"=="n" (
  .venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
  if errorlevel 1 goto fail
)
set /p discord="Install optional Discord bot support? [y/N] "
if /i "%discord%"=="y" (
  .venv\Scripts\python.exe -m pip install -r requirements-discord.txt
  if errorlevel 1 goto fail
)
echo Setup finished. Edit .env if desired, install Ollama, then run START_DESKTOP.bat.
pause
exit /b 0
:fail
echo Setup failed; review the error above and try again.
pause
exit /b 1
