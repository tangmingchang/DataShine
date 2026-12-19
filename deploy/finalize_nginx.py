# -*- coding: utf-8 -*-
"""Final nginx config: root domain serves app, www 301-redirects to root."""
import os
import paramiko
from remote import HOST, USER, PWD

CONF = """server {
    listen 80;
    listen [::]:80;
    server_name tangmingchang.cn www.tangmingchang.cn 43.129.96.127;
    return 301 https://tangmingchang.cn$request_uri;
}

server {
    listen 443 ssl;
    listen [::]:443 ssl;
    server_name www.tangmingchang.cn;

    ssl_certificate /etc/letsencrypt/live/tangmingchang.cn/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/tangmingchang.cn/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;

    return 301 https://tangmingchang.cn$request_uri;
}

server {
    listen 443 ssl;
    listen [::]:443 ssl;
    server_name tangmingchang.cn 43.129.96.127;

    ssl_certificate /etc/letsencrypt/live/tangmingchang.cn/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/tangmingchang.cn/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;

    client_max_body_size 50m;
    proxy_connect_timeout 60s;
    proxy_send_timeout 300s;
    proxy_read_timeout 300s;

    location / {
        proxy_pass http://127.0.0.1:8100;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
"""

local = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datashine.final.conf")
with open(local, "w", encoding="utf-8", newline="\n") as f:
    f.write(CONF)

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username=USER, password=PWD, timeout=20, banner_timeout=30)
sftp = c.open_sftp()
sftp.put(local, "/tmp/datashine.final.conf")
sftp.close()


def sh(cmd, t=180):
    ch = c.get_transport().open_session()
    ch.settimeout(t)
    ch.exec_command(cmd)
    out = b""
    while True:
        d = ch.recv(65536)
        if not d:
            break
        out += d
    code = ch.recv_exit_status()
    print(out.decode("utf-8", "ignore").rstrip(), flush=True)
    print(f"[exit {code}]", flush=True)
    ch.close()
    return code


sh("sudo cp /etc/nginx/sites-enabled/datashine /root/datashine.nginx.bak.$(date +%s)")
sh("sudo mv /tmp/datashine.final.conf /etc/nginx/sites-available/datashine")
sh("sudo nginx -t 2>&1")
sh("sudo systemctl reload nginx && sleep 2 && systemctl is-active nginx")
c.close()
