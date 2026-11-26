#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重测 A/B（A=synco 单设备直连、B=admin 单设备直连），按 C/D 方式（真实多轮 sandbox agent + P1/P2）。"""
import json
import shutil
import subprocess
import sys
import time
from collections import Counter

sys.path.insert(0, "D:/PAIR测试全量说明/Async-test")
from sandbox_agent import run_case_dag, set_direct, SANDBOX_ROOT

CASES = "D:/PAIR测试全量说明/Async-test/cases20.txt"
VENV = "D:/Async-RBench/.venv/Scripts/python.exe"


def run_p1p2(group, base_url):
    print("==== P1/P2 组 %s（直连 %s）====" % (group, base_url), flush=True)
    subprocess.run([
        VENV, "D:/PAIR测试全量说明/07_数据集替换方案/scripts/run_p1p2.py",
        "--bank", "D:/PAIR测试全量说明/07_数据集替换方案/out/p1p2_150/query_bank.json",
        "--group", group, "--base-url", base_url,
        "--out", "D:/PAIR测试全量说明/Async-test/p1p2-%s-v2.jsonl" % group,
    ], check=True)


def run_h(group, out_dir):
    print("==== H 组 %s（20 case，直连单设备 sandbox agent）====" % group, flush=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    cases = [l.strip() for l in open(CASES, encoding="utf-8") if l.strip()]
    results = []
    for i, cid in enumerate(cases, 1):
        shutil.rmtree(SANDBOX_ROOT / cid, ignore_errors=True)
        t0 = time.time()
        try:
            r = run_case_dag(cid)
            dt = time.time() - t0
            nodes = Counter(x["node"] for x in r["device_log"] if x["node"])
            results.append({"case": cid, "wall": round(dt, 1), "device_log": r["device_log"]})
            print("[H-%s %d/%d] %-40s wall=%.1fs 设备=%s" %
                  (group, i, len(cases), cid[:40], dt, dict(nodes)), flush=True)
        except Exception as e:
            results.append({"case": cid, "wall": round(time.time() - t0, 1), "error": str(e)[:200]})
            print("[H-%s %d/%d] %s ERROR %s" % (group, i, len(cases), cid, str(e)[:100]), flush=True)
        json.dump(results, open(out_dir / ("h-%s-results.json" % group), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    return results


if __name__ == "__main__":
    import pathlib
    out_dir = pathlib.Path("D:/PAIR测试全量说明/Async-test/full-v2")
    # A = synco 单设备
    set_direct("synco")
    run_p1p2("A", "http://127.0.0.1:11839/v1")
    run_h("A", out_dir)
    # B = admin 单设备
    set_direct("admin")
    run_p1p2("B", "http://127.0.0.1:11836/v1")
    run_h("B", out_dir)
    print("==== A/B 重测完成 ====", flush=True)