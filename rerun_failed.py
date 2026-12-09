#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""补跑失败 case（用修好的 scheduledOn/choices 代码），并合并进结果文件。"""
import json
import shutil
import sys
import time
from collections import Counter

sys.path.insert(0, "D:/PAIR测试全量说明/Async-ABCD")
from sandbox_agent import run_case_dag, SANDBOX_ROOT
from run_full_test import admin_engine

FAILED_C = ["git-conflict-and-cleanup-closure", "secure-release",
            "mab-cross-app-artifact-2763fffe05", "swe-late-constraint-148b2c69f6"]
FAILED_D = ["mab-cross-app-artifact-2763fffe05"]


def rerun_group(group, cases):
    path = "D:/PAIR测试全量说明/Async-ABCD/full-v2/h-%s-results.json" % group
    results = json.load(open(path, encoding="utf-8"))
    by_case = {r["case"]: r for r in results}
    for cid in cases:
        shutil.rmtree(SANDBOX_ROOT / cid, ignore_errors=True)
        t0 = time.time()
        try:
            r = run_case_dag(cid)
            dt = time.time() - t0
            nodes = Counter(x["node"] for x in r["device_log"] if x["node"])
            by_case[cid] = {"case": cid, "wall": round(dt, 1), "device_log": r["device_log"]}
            print("[rerun %s] %-40s OK wall=%.1fs 设备=%s" % (group, cid, dt, dict(nodes)), flush=True)
        except Exception as e:
            by_case[cid] = {"case": cid, "wall": round(time.time() - t0, 1), "error": str(e)[:200]}
            print("[rerun %s] %-40s STILL-ERROR %s" % (group, cid, str(e)[:80]), flush=True)
    order = [r["case"] for r in results]
    new_results = [by_case[c] for c in order]
    json.dump(new_results, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    errs = [x for x in new_results if "error" in x]
    print("[rerun %s] 完成后错误数=%d %s" % (group, len(errs), ",".join(x["case"][:25] for x in errs)), flush=True)


if __name__ == "__main__":
    admin_engine("down")
    rerun_group("C", FAILED_C)
    admin_engine("up")
    rerun_group("D", FAILED_D)
    print("==== 补跑完成 ====", flush=True)