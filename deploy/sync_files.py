# -*- coding: utf-8 -*-
"""Upload changed files and byte-compile all python files with py3.10."""
import os, sys
import paramiko
from remote import HOST, USER, PWD

LOCAL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ["services/analysis_service/app/stats_lab.py"]

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username=USER, password=PWD, timeout=20, banner_timeout=30)
sftp = c.open_sftp()
for rel in FILES:
    local = os.path.join(LOCAL_ROOT, rel.replace("/", os.sep))
    remote = "/opt/datashine/" + rel
    sftp.put(local, remote)
    print("put", rel)
sftp.close()


def sh(cmd, t=300):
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


sh("cd /opt/datashine && find services -name '*.py' | xargs .venv/bin/python -m py_compile 2>&1 | head -20; echo COMPILE_DONE")
c.close()
