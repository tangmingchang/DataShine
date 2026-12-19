# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote import run

run([
    "sudo openssl x509 -in /etc/letsencrypt/live/tangmingchang.cn/fullchain.pem -noout -text | grep -A1 'Subject Alternative Name'",
    "sudo systemctl reload nginx && systemctl is-active nginx",
    "curl -s -m 10 -o /dev/null -w 'local_subdomain %{http_code}\\n' https://127.0.0.1/ -H 'Host: datashine.tangmingchang.cn' -k",
], timeout=300)
