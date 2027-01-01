@echo off
cd /d "%~dp0"
where go >nul 2>&1
if errorlevel 1 (
 echo Install Go from go.dev if you want to build an alternative launcher.
 pause
 exit /b 1
)
set GOOS=windows
set GOARCH=amd64
set CGO_ENABLED=0
go build -trimpath -ldflags "-H=windowsgui -s -w" -o ASK.exe launcher\main.go
pause
