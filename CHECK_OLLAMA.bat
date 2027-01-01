@echo off
cd /d "%~dp0"
echo Checking locally installed models...
ollama list
echo.
echo Checking connection to the Ollama API...
curl.exe --max-time 8 http://127.0.0.1:11434/api/tags
echo.
echo If your model is missing, run: ollama pull qwen2.5:3b
echo To test generation directly: ollama run qwen2.5:3b
pause
