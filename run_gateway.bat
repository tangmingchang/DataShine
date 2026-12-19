@echo off
cd /d "%~dp0"
"C:\ProgramData\anaconda3\python.exe" -m uvicorn services.gateway.gateway_app.main:app --host 127.0.0.1 --port 8100 > "%~dp0logs\gw.out.log" 2> "%~dp0logs\gw.err.log"
