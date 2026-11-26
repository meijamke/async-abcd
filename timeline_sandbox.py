#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 sandbox_agent 的 device-log.json 生成"每 agent 时间轴"（设备着色），对齐 mini timeline 风格。"""
import json
import pathlib
import sys

COLORS = {"jiuwen": "#2a78d6", "synco": "#1baf7a", "admin": "#eb6834", "?": "#999"}


def gen(log_path: str, out_path: str):
    log = json.loads(pathlib.Path(log_path).read_text(encoding="utf-8"))
    roles = {}
    for r in log:
        roles.setdefault(r.get("role") or "?", []).append(r)
    t0 = min((r["t0"] for r in log if r.get("t0")), default=0)
    total = max((r["t0"] + r["seconds"] for r in log if r.get("t0")), default=1) - t0

    lanes = []
    for role in sorted(roles):
        blocks = []
        for r in roles[role]:
            left = (r["t0"] - t0) / total * 100
            w = max(r["seconds"] / total * 100, 0.5)
            node = r.get("node") or "?"
            color = COLORS.get(node, "#999")
            blocks.append('<div class="block" style="left:%.2f%%;width:%.2f%%;background:%s" '
                          'title="%s turn%s · %s · %.1fs"></div>'
                          % (left, w, color, role, r.get("turn"), node, r["seconds"]))
        lanes.append('<div class="lane"><div class="lbl">%s</div><div class="track">%s</div></div>'
                     % (role, "".join(blocks)))

    html = HTML.replace("__LANES__", "".join(lanes)).replace("__TOTAL__", "%.1fs" % total)
    pathlib.Path(out_path).write_text(html, encoding="utf-8")
    print("wrote", out_path, "| agents=%d | total=%s" % (len(roles), "%.1fs" % total))


HTML = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>sandbox_agent 每 agent 时间轴</title>
<style>
body{margin:0;background:#f4f6f8;color:#172530;font:14px/1.6 -apple-system,"Segoe UI","PingFang SC",sans-serif}
main{max-width:1000px;margin:auto;padding:28px 20px}
h1{font-size:20px;margin:6px 0}
.legend{display:flex;gap:16px;font-size:13px;margin:12px 0}
.dot{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:5px}
.lane{display:grid;grid-template-columns:180px 1fr;align-items:center;min-height:30px;border-bottom:1px dashed #ddd}
.lbl{font-size:12px;text-align:right;padding-right:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.track{position:relative;height:26px}
.block{position:absolute;top:4px;height:18px;border-radius:4px;cursor:pointer}
</style></head><body><main>
<h1>sandbox_agent 每 agent 时间轴（设备着色）</h1>
<div class="legend"><span><i class="dot" style="background:#2a78d6"></i>jiuwen</span><span><i class="dot" style="background:#1baf7a"></i>synco</span><span><i class="dot" style="background:#eb6834"></i>admin</span></div>
<p class="small" style="color:#536576">总时长 __TOTAL__ · 色块=一次 LLM 调用，颜色=设备，宽度=耗时，悬停看详情</p>
__LANES__
</main></body></html>"""


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python timeline_sandbox.py <device-log.json> [out.html]")
        sys.exit(1)
    lp = sys.argv[1]
    op = sys.argv[2] if len(sys.argv) > 2 else pathlib.Path(lp).with_suffix(".html")
    gen(lp, str(op))
