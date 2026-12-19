# -*- coding: utf-8 -*-
"""Configure nginx reverse proxy for the gateway."""
import os
import paramiko
from remote import HOST, USER, PWD

CONF = """server {
    listen 80;
    listen [::]:80;
    server_name tangmingchang.cn www.tangmingchang.cn 43.129.96.127;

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

local = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datashine.nginx.conf")
with open(local, "w", encoding="utf-8", newline="\n") as f:
    f.write(CONF)

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username=USER, password=PWD, timeout=20, banner_timeout=30)
sftp = c.open_sftp()
sftp.put(local, "/tmp/datashine.nginx.conf")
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


sh("sudo mv /tmp/datashine.nginx.conf /etc/nginx/sites-available/datashine && sudo ln -sf /etc/nginx/sites-available/datashine /etc/nginx/sites-enabled/datashine && sudo rm -f /etc/nginx/sites-enabled/default")
sh("sudo nginx -t 2>&1")
sh("sudo systemctl reload nginx && sleep 2 && systemctl is-active nginx")
sh("curl -s -m 10 -o /dev/null -w 'local_via_nginx %{http_code}\\n' http://127.0.0.1/")
c.close()
