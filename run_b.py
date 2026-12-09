#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B 组重测（admin 单设备直连）：P1/P2 B + H B。"""
import json
import shutil
import subprocess
import sys
import time
from collections import Counter

sys.path.insert(0, "D:/PAIR测试全量说明/Async-ABCD")
from sandbox_agent import run_case_dag, set_direct, SANDBOX_ROOT

CASES = "D:/PAIR测试全量说明/Async-ABCD/cases20.txt"
VENV = "D:/Async-RBench/.venv/Scripts/python.exe"
OUT_DIR = "D:/PAIR测试全量说明/Async-ABCD/full-v2"


def run_p1p2():
    print("==== P1/P2 组 B（直连 admin 11836）====", flush=True)
    subprocess.run([
        VENV, "D:/PAIR测试全量说明/07_数据集替换方案/scripts/run_p1p2.py",
        "--bank", "D:/PAIR测试全量说明/07_数据集替换方案/out/p1p2_150/query_bank.json",
        "--group", "B", "--base-url", "http://127.0.0.1:11836/v1",
        "--out", "D:/PAIR测试全量说明/Async-ABCD/p1p2-B-v2.jsonl",
    ], check=True)


def run_h():
    print("==== H 组 B（20 case，admin 直连单设备）====", flush=True)
    cases = [l.strip() for l in open(CASES, encoding="utf-8") if l.strip()]
    results = []
    for i, cid in enumerate(cases, 1):
        shutil.rmtree(SANDBOX_ROOT / cid, ignore_errors=True)
        t0 = time.time()
        try:
            r = run_case_dag(cid)
            results.append({"case": cid, "wall": round(time.time() - t0, 1), "device_log": r["device_log"]})
            nodes = Counter(x["node"] for x in r["device_log"] if x["node"])
            print("[H-B %d/%d] %-40s wall=%.1fs 设备=%s" % (i, len(cases), cid[:40], time.time() - t0, dict(nodes)), flush=True)
        except Exception as e:
            results.append({"case": cid, "wall": round(time.time() - t0, 1), "error": str(e)[:200]})
            print("[H-B %d/%d] %s ERROR %s" % (i, len(cases), cid, str(e)[:100]), flush=True)
        json.dump(results, open(OUT_DIR + "/h-B-results.json", "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    print("==== H B 完成 ====", flush=True)


if __name__ == "__main__":
    set_direct("admin")
    run_p1p2()
    run_h()