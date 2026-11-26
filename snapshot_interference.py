#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""记录 3 台 Mac 的干扰快照到 干扰日志.jsonl（不中断测试）。"""
import paramiko
import json
import urllib.request
import datetime

NODES = [("jiuwen", "192.168.x.x", "jiuwen", "REDACTED"),
         ("synco", "192.168.x.x", "synco", "REDACTED"),
         ("admin", "192.168.x.x", "admin", "REDACTED")]


def main():
    snap = {"time": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00")}
    for name, ip, user, pwd in NODES:
        ping = False
        gpu = None
        try:
            d = json.loads(urllib.request.urlopen("http://%s:14318/v1/node-info" % ip, timeout=5).read().decode())
            ping = True
            gpu = (d.get("GPUs") or [{}])[0].get("utilization_percent")
        except Exception:
            pass
        cpu = -1
        try:
            c = paramiko.SSHClient()
            c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            c.connect(ip, username=user, password=pwd, timeout=10, look_for_keys=False, allow_agent=False)
            _, o, _ = c.exec_command("ps aux | awk '$3>50{print}' | wc -l")
            cpu = int(o.read().decode().strip() or 0)
            c.close()
        except Exception:
            pass
        snap.update({"%s_ping" % name: ping, "%s_gpu" % name: gpu, "%s_cpu_high" % name: cpu})
    with open("D:/PAIR测试全量说明/Async-test/干扰日志.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(snap, ensure_ascii=False) + "\n")
    print("snapshot:", json.dumps(snap, ensure_ascii=False))


if __name__ == "__main__":
    main()