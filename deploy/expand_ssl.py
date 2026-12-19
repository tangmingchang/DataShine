# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote import run

run([
    "sudo certbot --nginx -d tangmingchang.cn -d www.tangmingchang.cn --expand --non-interactive --agree-tos -m 2524981693@qq.com --redirect 2>&1 | tail -12",
    "sudo cat /etc/nginx/sites-enabled/datashine",
], timeout=600)
