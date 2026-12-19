# -*- coding: utf-8 -*-
"""Upload tarball and extract on server."""
import os, sys, time
import paramiko
from remote import HOST, USER, PWD

LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ds.tar.gz")
REMOTE = "/tmp/ds.tar.gz"

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username=USER, password=PWD, timeout=20, banner_timeout=30)

sftp = c.open_sftp()
size = os.path.getsize(LOCAL)
t0 = time.time()
last = [0]


def cb(done, total):
    pct = done * 100 // total
    if pct >= last[0] + 5 or done == total:
        last[0] = pct
        print(f"  upload {pct}%  {done/1048576:.1f}/{total/1048576:.1f} MB", flush=True)


sftp.put(LOCAL, REMOTE, callback=cb)
sftp.close()
print(f"uploaded in {time.time()-t0:.1f}s")


def sh(cmd, t=600):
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


sh("sudo mkdir -p /opt/datashine && sudo chown -R ubuntu:ubuntu /opt/datashine")
sh("tar -xzf /tmp/ds.tar.gz -C /opt/datashine && ls /opt/datashine")
c.close()
