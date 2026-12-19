# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote import run

run([
    "sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq certbot python3-certbot-nginx 2>&1 | tail -3",
    "certbot --version",
    "sudo certbot --nginx -d tangmingchang.cn --non-interactive --agree-tos -m 2524981693@qq.com --redirect 2>&1 | tail -25",
], timeout=900)
