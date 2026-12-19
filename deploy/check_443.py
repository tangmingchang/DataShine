# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote import run

run([
    "sudo ss -lntp | grep -E ':80|:443' || echo no-listen",
    "curl -sk -m 10 -o /dev/null -w 'local_https %{http_code}\\n' https://127.0.0.1/ -H 'Host: tangmingchang.cn'",
    "sudo ufw status 2>/dev/null | head -5 || echo ufw-na",
    "sudo iptables -L INPUT -n --line-numbers 2>/dev/null | head -10",
], timeout=180)
