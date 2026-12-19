# -*- coding: utf-8 -*-
"""Install systemd units for the three services and start them."""
import os, sys
import paramiko
from remote import HOST, USER, PWD

ROOT = "/opt/datashine"
SERVICES = [
    ("gateway", "services.gateway.gateway_app.main:app", 8100),
    ("analysis", "services.analysis_service.app.main:app", 8101),
    ("crawler", "services.crawler_service.app.main:app", 8102),
]

UNIT = """[Unit]
Description=DataShine {name} service
After=network.target

[Service]
Type=simple
User=ubuntu
Group=ubuntu
WorkingDirectory={root}
Environment=PYTHONUNBUFFERED=1
EnvironmentFile=-{root}/.env
ExecStart={root}/.venv/bin/python -m uvicorn {target} --host 127.0.0.1 --port {port}
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
"""

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username=USER, password=PWD, timeout=20, banner_timeout=30)
sftp = c.open_sftp()

for name, target, port in SERVICES:
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"datashine-{name}.service")
    content = UNIT.format(name=name, root=ROOT, target=target, port=port)
    with open(local, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    sftp.put(local, f"/tmp/datashine-{name}.service")
    print(f"staged {name}")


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


for name, _, _ in SERVICES:
    sh(f"sudo mv /tmp/datashine-{name}.service /etc/systemd/system/ && sudo chmod 644 /etc/systemd/system/datashine-{name}.service")

sh("sudo systemctl daemon-reload && sudo systemctl enable -q datashine-gateway datashine-analysis datashine-crawler 2>&1 | tail -3")
sh("sudo systemctl start datashine-gateway datashine-analysis datashine-crawler; sleep 12; systemctl is-active datashine-gateway datashine-analysis datashine-crawler")
sh("curl -s -m 8 -o /dev/null -w 'gw %{http_code}\\n' http://127.0.0.1:8100/ ; curl -s -m 8 http://127.0.0.1:8100/health | head -c 400")
c.close()
