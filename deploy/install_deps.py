# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote import run

run([
    "ls -la /opt/datashine/.env /opt/datashine/requirements.txt",
    "cd /opt/datashine && python3 -m venv .venv && .venv/bin/pip install -q --upgrade pip 2>&1 | tail -2",
    "cd /opt/datashine && .venv/bin/pip install -q -r requirements.txt 2>&1 | tail -15",
    "cd /opt/datashine && .venv/bin/python -c \"import fastapi,uvicorn,pandas,numpy,scipy,matplotlib,duckdb,httpx; print('deps ok')\"",
], timeout=2400)
