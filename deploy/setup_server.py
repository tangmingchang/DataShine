# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remote import run

CMDS = [
    "sudo fallocate -l 2G /swapfile 2>/dev/null || true; sudo chmod 600 /swapfile; sudo mkswap /swapfile >/dev/null 2>&1 || true; sudo swapon /swapfile 2>/dev/null || true; free -h | head -3",
    "grep -qF '/swapfile none swap sw 0 0' /etc/fstab || echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null",
    "sudo apt-get update -qq -y 2>&1 | tail -3",
    "sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq nginx python3-venv python3-pip rsync 2>&1 | tail -5",
    "nginx -v 2>&1; python3 -V; free -h | head -2",
]
run(CMDS, timeout=900)
