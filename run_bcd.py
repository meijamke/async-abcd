#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""续跑 B/C/D（A 已完成跳过；B 之前因 502 失败，重跑）。"""
import json
import pathlib
import sys

sys.path.insert(0, "D:/PAIR测试全量说明/Async-test")
from run_abcd import set_eligible, run_p1p2, run_h


def main():
    out_dir = pathlib.Path("D:/PAIR测试全量说明/Async-test/ABCD")
    out_dir.mkdir(parents=True, exist_ok=True)
    # B（只 admin）：清掉之前的 502 错误结果，重跑
    (out_dir / "h-B-results.json").unlink(missing_ok=True)
    set_eligible({"admin"})
    run_p1p2("B")
    run_h("B", out_dir)
    # C（jiuwen + synco）
    set_eligible({"jiuwen", "synco"})
    run_p1p2("C")
    run_h("C", out_dir)
    # D（三机）
    set_eligible({"jiuwen", "synco", "admin"})
    run_p1p2("D")
    run_h("D", out_dir)
    print("==== B/C/D 完成 ====", flush=True)


if __name__ == "__main__":
    main()