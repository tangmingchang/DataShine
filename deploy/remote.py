# -*- coding: utf-8 -*-
"""Remote helper: run shell commands on the Tencent Cloud server over SSH."""
import os, sys, paramiko

HOST = os.environ.get("DS_HOST", "43.129.96.127")
USER = os.environ.get("DS_USER", "ubuntu")
PWD = os.environ.get("DS_PWD", "")


def run(cmds, timeout=900, quiet=False):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PWD, timeout=20, banner_timeout=30)
    out_all = []
    for cmd in cmds:
        if not quiet:
            print(f"\n$ {cmd}", flush=True)
        chan = c.get_transport().open_session()
        chan.settimeout(timeout)
        chan.exec_command(cmd)
        out = b""
        while True:
            data = chan.recv(65536)
            if not data:
                break
            out += data
        code = chan.recv_exit_status()
        txt = out.decode("utf-8", "ignore")
        out_all.append((cmd, code, txt))
        print(txt.rstrip(), flush=True)
        print(f"[exit {code}]", flush=True)
        chan.close()
    c.close()
    return out_all


if __name__ == "__main__":
    script = sys.argv[1] if len(sys.argv) > 1 else "probe"
    if script == "probe":
        run([
            "hostname; uname -a",
            "cat /etc/os-release | head -3",
            "free -h; df -h /",
            "which docker docker-compose nginx git curl || true",
            "systemctl is-active docker 2>/dev/null || echo docker-inactive",
        ])
    else:
        run([script])
