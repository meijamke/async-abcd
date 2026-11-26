#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A 组重测（synco 单设备）——续跑 H A（P1/P2 A 已完成，跳过）。"""
import json
import shutil
import sys
import time
from collections import Counter

sys.path.insert(0, "D:/PAIR测试全量说明/Async-test")
from sandbox_agent import run_case_dag, set_direct, SANDBOX_ROOT

CASES = "D:/PAIR测试全量说明/Async-test/cases20.txt"
OUT = "D:/PAIR测试全量说明/Async-test/full-v2/h-A-results.json"


def main():
    set_direct("synco")
    done = {}
    try:
        done = {x["case"]: x for x in json.load(open(OUT, encoding="utf-8"))}
    except Exception:
        pass
    cases = [l.strip() for l in open(CASES, encoding="utf-8") if l.strip()]
    results = []
    for i, cid in enumerate(cases, 1):
        if cid in done:
            results.append(done[cid])
            continue
        shutil.rmtree(SANDBOX_ROOT / cid, ignore_errors=True)
        t0 = time.time()
        try:
            r = run_case_dag(cid)
            results.append({"case": cid, "wall": round(time.time() - t0, 1), "device_log": r["device_log"]})
            nodes = Counter(x["node"] for x in r["device_log"] if x["node"])
            print("[H-A %d/%d] %-40s wall=%.1fs 设备=%s" % (i, len(cases), cid[:40], time.time() - t0, dict(nodes)), flush=True)
        except Exception as e:
            results.append({"case": cid, "wall": round(time.time() - t0, 1), "error": str(e)[:200]})
            print("[H-A %d/%d] %s ERROR %s" % (i, len(cases), cid, str(e)[:100]), flush=True)
        json.dump(results, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("==== H A 完成 ====", flush=True)


if __name__ == "__main__":
    main()