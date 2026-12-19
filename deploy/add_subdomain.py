# -*- coding: utf-8 -*-
"""Add datashine subdomain to certificate and nginx."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote import run

run([
    "sudo cp -r /etc/nginx/sites-available/datashine /root/datashine.conf.bak.$(date +%s)",
    "sudo certbot certonly --nginx -d tangmingchang.cn -d www.tangmingchang.cn -d datashine.tangmingchang.cn "
    "--cert-name tangmingchang.cn --expand --non-interactive --agree-tos -m 2524981693@qq.com 2>&1 | tail -12",
    "sudo sed -i 's/server_name tangmingchang.cn 43.129.96.127;/server_name tangmingchang.cn datashine.tangmingchang.cn 43.129.96.127;/' /etc/nginx/sites-available/datashine",
    "grep -n 'server_name' /etc/nginx/sites-available/datashine",
    "sudo nginx -t 2>&1",
    "sudo systemctl reload nginx && sleep 2 && systemctl is-active nginx",
], timeout=900)
