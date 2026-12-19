# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote import run

run([
    "sleep 20; systemctl is-active datashine-gateway datashine-analysis datashine-crawler",
    "curl -s -m 10 -o /dev/null -w 'an_health %{http_code}\\n' http://127.0.0.1:8101/health; curl -s -m 10 -o /dev/null -w 'cr_health %{http_code}\\n' http://127.0.0.1:8102/health",
    "curl -s -m 15 http://127.0.0.1:8100/health",
    "sudo journalctl -u datashine-analysis -n 25 --no-pager",
    "sudo journalctl -u datashine-gateway -n 25 --no-pager",
], timeout=300)
