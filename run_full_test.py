#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""完整正式测试：P1/P2 C/D + H C/D（各 1 轮，真实多轮 sandbox agent + admission 精确采设备 + prepare + 优化 daemon）。"""
import json
import shutil
import statistics
import subprocess
import sys
import time

sys.path.insert(0, "D:/PAIR测试全量说明/Async-test")
from sandbox_agent import run_case_dag, SANDBOX_ROOT, MODEL

CASES = "D:/PAIR测试全量说明/Async-test/cases20.txt"
VENV = "D:/Async-RBench/.venv/Scripts/python.exe"


def admin_engine(action):
    import paramiko
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect("192.168.x.x", username="admin", password="REDACTED", timeout=20,
              look_for_keys=False, allow_agent=False)

    def run(cmd, t=60):
        _, o, _ = c.exec_command(cmd, timeout=t)
        return o.read().decode("utf-8", "replace")

    if action == "down":
        run("pkill -f 'Ollama.app/Contents/Resources/ollama serve'; sleep 3")
        print("[admin] engine stopped", flush=True)
    else:
        run('OLLAMA_HOST="127.0.0.1:11435" nohup /Applications/Ollama.app/Contents/Resources/ollama serve '
            '>/tmp/ollama-11435.log 2>&1 &')
        ok = False
        for _ in range(8):
            time.sleep(5)
            out = run("lsof -nP -iTCP:11435 -sTCP:LISTEN 2>/dev/null | awk 'NR>1{print $1}'")
            if "ollama" in out:
                ok = True
                break
        if not ok:
            raise SystemExit("FAIL: admin 11435 未监听")
        run('curl -s --max-time 240 http://127.0.0.1:11435/api/generate '
            '-d \'{"model":"qwen3.6:35b-a3b-q4_K_M","prompt":"hi","stream":false,"options":{"num_predict":1}}\' '
            '-o /dev/null 2>&1', 260)
        print("[admin] 11435 up", flush=True)
    c.close()


def run_p1p2(group):
    print("==== P1/P2 组 %s ====" % group, flush=True)
    subprocess.run([
        VENV, "D:/PAIR测试全量说明/07_数据集替换方案/scripts/run_p1p2.py",
        "--bank", "D:/PAIR测试全量说明/07_数据集替换方案/out/p1p2_150/query_bank.json",
        "--group", group, "--base-url", "http://127.0.0.1:11434/v1",
        "--out", "D:/PAIR测试全量说明/Async-test/p1p2-%s-v2.jsonl" % group,
    ], check=True)


def run_h(group, out_dir):
    print("==== H 组 %s（20 case，真实多轮 sandbox agent）====" % group, flush=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    cases = [l.strip() for l in open(CASES, encoding="utf-8") if l.strip()]
    results = []
    for i, cid in enumerate(cases, 1):
        # 清空该 case 的沙盒目录
        shutil.rmtree(SANDBOX_ROOT / cid, ignore_errors=True)
        t0 = time.time()
        try:
            r = run_case_dag(cid)
            dt = time.time() - t0
            results.append({"case": cid, "wall": round(dt, 1), "device_log": r["device_log"]})
            # 统计该 case 的设备分布
            from collections import Counter
            nodes = Counter(x["node"] for x in r["device_log"] if x["node"])
            print("[H-%s %d/%d] %-40s wall=%.1fs 设备=%s" %
                  (group, i, len(cases), cid[:40], dt, dict(nodes)), flush=True)
        except Exception as e:
            dt = time.time() - t0
            results.append({"case": cid, "wall": round(dt, 1), "error": str(e)[:200]})
            print("[H-%s %d/%d] %s ERROR %s" % (group, i, len(cases), cid, str(e)[:100]), flush=True)
        json.dump(results, open(out_dir / ("h-%s-results.json" % group), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    return results


if __name__ == "__main__":
    out_dir = __import__("pathlib").Path("D:/PAIR测试全量说明/Async-test/full-v2")
    # 1) prepare 3 台
    from prepare_engines import main as prepare_all
    prepare_all()
    # 2) C 组（停 admin）
    admin_engine("down")
    run_p1p2("C")
    run_h("C", out_dir)
    # 3) D 组（恢复 admin）
    admin_engine("up")
    run_p1p2("D")
    run_h("D", out_dir)
    print("==== 完整测试 C+D 全部完成 ====", flush=True)