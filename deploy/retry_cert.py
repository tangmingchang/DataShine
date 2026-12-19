# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote import run

run([
    "sudo certbot certonly --nginx -d tangmingchang.cn -d www.tangmingchang.cn -d datashine.tangmingchang.cn "
    "--cert-name tangmingchang.cn --expand --non-interactive --agree-tos -m 2524981693@qq.com 2>&1 | tail -10",
], timeout=600)
