#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跑 DAG 派发 + 统计本次 LLM 调用的设备分布（通过 daemon job-id 增量）。"""
import json
import socket
import sys
import time
from collections import Counter

sys.path.insert(0, "D:/PAIR测试全量说明/Async-test")
import sandbox_agent as s

DAEMON = ("127.0.0.1", 18700)
PAIR_UUID = {"2e80a881-7945-4d87-817c-0a789192d9d2": "jiuwen",
             "63988b33-21c7-4882-ba4c-ef0ee6b4bf02": "synco",
             "f9ba94bb-00a7-4c63-a025-4719eb452674": "admin"}


def daemon_jobs():
    sock = socket.socket()
    sock.settimeout(15)
    sock.connect(DAEMON)
    sock.sendall(json.dumps({"op": "jobs"}).encode() + b"\n")
    r = json.loads(sock.makefile("rb").readline())
    sock.close()
    return r.get("jobs", [])


def main():
    case = sys.argv[1] if len(sys.argv) > 1 else "data-recovery-service"
    before = daemon_jobs()
    before_max = max((int(j.get("id", 0) or 0) for j in before), default=0)
    print("=== 试运行前：daemon 最大 job id=%d ===" % before_max, flush=True)

    t0 = time.time()
    result = s.run_case_dag(case)
    wall = time.time() - t0

    after = daemon_jobs()
    new_jobs = [j for j in after if (int(j.get("id", 0) or 0) > before_max)]
    nodes = Counter(j.get("scheduledOn") for j in new_jobs)
    print("\n=== 试运行完成：wall=%.1fs 新产生 job=%d ===" % (wall, len(new_jobs)), flush=True)
    print("=== 设备分布（scheduledOn）===", flush=True)
    for n, c in nodes.most_common():
        print("  %s: %d (%.1f%%)" % (PAIR_UUID.get(n, n), c, c / (len(new_jobs) or 1) * 100))
    print("=== 命中设备数: %d / 3 ===" % len(nodes), flush=True)


if __name__ == "__main__":
    main()
