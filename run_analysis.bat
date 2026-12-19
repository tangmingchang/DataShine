@echo off
cd /d "%~dp0"
"C:\ProgramData\anaconda3\python.exe" -m uvicorn services.analysis_service.app.main:app --host 127.0.0.1 --port 8101 > "%~dp0logs\an.out.log" 2> "%~dp0logs\an.err.log"
