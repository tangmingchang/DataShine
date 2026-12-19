@echo off
cd /d "%~dp0"
"C:\ProgramData\anaconda3\python.exe" -m uvicorn services.crawler_service.app.main:app --host 127.0.0.1 --port 8102 > "%~dp0logs\cr.out.log" 2> "%~dp0logs\cr.err.log"
