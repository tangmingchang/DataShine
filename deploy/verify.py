# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote import run

run([
    "sudo systemctl restart datashine-analysis; sleep 15; systemctl is-active datashine-analysis",
    "curl -s -m 10 -o /dev/null -w 'an %{http_code}\\n' http://127.0.0.1:8101/health",
    "curl -s -m 20 http://127.0.0.1:8100/health",
    "curl -s -m 10 -o /dev/null -w 'home %{http_code}\\n' http://127.0.0.1:8100/",
    "curl -s -m 10 -o /dev/null -w 'lit %{http_code}\\n' http://127.0.0.1:8100/literature",
    "curl -s -m 10 -o /dev/null -w 'skill %{http_code}\\n' http://127.0.0.1:8100/api/v1/skill/status",
    "curl -s -m 10 -o /dev/null -w 'llm %{http_code}\\n' http://127.0.0.1:8100/api/v1/llm/status",
], timeout=300)
