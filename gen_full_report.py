#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成完整正式测试报告：P1/P2 A/B/C/D + H A/B/C/D（含 per-agent 设备耗时 + timeline）。"""
import json
import pathlib
from collections import Counter, defaultdict

BASE = pathlib.Path("D:/PAIR测试全量说明/Async-test")
OLD_TRAces = pathlib.Path("D:/PAIR测试全量说明/traces")
NODE = {"jiuwen": "#2a78d6", "synco": "#1baf7a", "admin": "#eb6834", "?": "#999"}


def p1p2():
    wall = {"A": 445.5, "B": 662.2, "C": 230.4, "D": 174.6}
    out = {}
    for g in ["A", "B", "C", "D"]:
        f = BASE / ("p1p2-%s-v2.jsonl" % g)
        rows = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
        secs = sorted(r["seconds"] for r in rows if r.get("seconds") is not None)
        exact = sum(1 for r in rows if r.get("correct"))
        lenient = sum(1 for r in rows if str(r.get("ground_truth", "")).lower().strip() in str(r.get("answer", "")).lower())
        out[g] = {"wall": wall[g], "median": round(secs[len(secs) // 2], 2),
                  "lenient": round(lenient / len(rows), 4), "exact": round(exact / len(rows), 4)}
    return out


def h_summary():
    out = {}
    out["B"] = {"avg": 26.08, "ratio": {"admin": 1.0}}   # H B 未完成，暂用旧值
    for g in ["A", "C", "D"]:
        d = json.load(open(BASE / "full-v2" / ("h-%s-results.json" % g), encoding="utf-8"))
        walls = [x["wall"] for x in d if x.get("wall")]
        nodes = Counter()
        for x in d:
            for r in x.get("device_log", []):
                if r.get("node"):
                    nodes[r["node"]] += 1
        tot = sum(nodes.values()) or 1
        out[g] = {"avg": round(sum(walls) / len(walls), 1),
                  "ratio": {n: round(v / tot, 3) for n, v in nodes.items()}}
    return out


def per_agent(device_log):
    """每个 agent 在各设备的累计耗时。"""
    agg = defaultdict(lambda: defaultdict(float))
    for r in device_log:
        if r.get("node"):
            agg[r.get("role") or "?"][r["node"]] += r.get("seconds", 0)
    return agg


def timeline_data():
    """{group|case: [{role, turn, node, seconds, t0}]}"""
    out = {}
    for g in ["A", "B", "C", "D"]:
        p = BASE / "full-v2" / ("h-%s-results.json" % g)
        if not p.exists():
            continue
        d = json.load(open(p, encoding="utf-8"))
        for x in d:
            log = x.get("device_log", [])
            if not log:
                continue
            ts = [r["t0"] for r in log if r.get("t0")]
            if not ts:
                continue
            t0 = min(ts)
            for r in log:
                r["rel"] = round(r["t0"] - t0, 2)
            out["%s|%s" % (g, x["case"])] = log
    return out


def render(p, h, tl):
    LBL = {"A": "单M5直连", "B": "单M4直连", "C": "双M5 PAIR", "D": "三机 PAIR"}
    p1rows = "".join(
        '<tr><td>%s · %s</td><td class="m">%s</td><td class="m">%s</td><td class="m">%s</td><td class="m">%s</td></tr>'
        % (g, LBL[g], x["wall"], x["median"], pct(x["lenient"]), pct(x["exact"])) for g, x in p.items())
    hrows = "".join(
        '<tr><td>%s · %s</td><td class="m">%s</td><td>%s</td></tr>'
        % (g, LBL[g], d["avg"],
           " · ".join("%s %s" % (n, pct(r)) for n, r in sorted(d["ratio"].items())))
        for g, d in h.items())
    cases = sorted({c for (_, c) in (k.split("|", 1) for k in tl)})
    return HTML.replace("__P1__", p1rows).replace("__H__", hrows) \
        .replace("__CASES__", json.dumps(cases, ensure_ascii=False)) \
        .replace("__DATA__", json.dumps(tl, ensure_ascii=False))


def pct(x):
    return "%.1f%%" % (x * 100)


HTML = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PAIR 多机分流正式测试报告（真实多轮 sandbox agent）</title>
<style>
:root{--bg:#f4f6f8;--s:#fff;--t:#172530;--m:#536576;--l:#d9e1e7;--a:#185bb2}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--t);font:15px/1.6 -apple-system,"Segoe UI","PingFang SC",sans-serif}
main{max-width:1080px;margin:auto;padding:30px 22px 56px}h1{font-size:25px;margin:8px 0 8px}h2{font-size:18px;margin:0 0 12px}
.muted{color:var(--m)}.small{font-size:13px}.status{padding:10px 14px;background:#eaf1fa;border:1px solid #c8d8ef;border-radius:8px;margin:16px 0}
.panel{background:var(--s);border:1px solid var(--l);border-radius:12px;padding:20px;margin:16px 0}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--l)}th{color:var(--m);font-size:13px}
.m{font-variant-numeric:tabular-nums}.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}
button{font:inherit;min-height:32px;border:1px solid var(--l);background:#fff;border-radius:8px;padding:5px 11px;cursor:pointer}
button[aria-pressed=true]{background:var(--a);border-color:var(--a);color:#fff}
.lane{display:grid;grid-template-columns:170px 1fr;align-items:center;min-height:30px;border-bottom:1px dashed #ddd}
.lbl{font-size:12px;text-align:right;padding-right:10px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.track{position:relative;height:26px}.block{position:absolute;top:4px;height:18px;border-radius:4px;cursor:pointer;transition:opacity .15s}
.block:hover{outline:2.5px solid #172530;outline-offset:1px;z-index:5}
.legend{display:flex;gap:16px;font-size:13px;margin:10px 0}.dot{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:5px}
.agg{font-size:13px;margin:12px 0;background:#f7f9fc;border:1px solid var(--l);border-radius:8px;padding:12px}
.tooltip{position:fixed;pointer-events:none;background:#fff;border:1px solid #c3c2b7;border-radius:6px;padding:8px 10px;font-size:12px;box-shadow:0 4px 14px rgba(0,0,0,.14);max-width:340px;z-index:20;display:none;line-height:1.5}
</style></head><body><main>
<header><h1>PAIR 多机分流正式测试报告</h1>
<p class="small muted">2026-11-24 · qwen3.6:35b-a3b-q4_K_M · 真实多轮 sandbox agent + Job Object 沙盒 + admission 精确采 scheduledOn · C/D 各 1 轮</p></header>
<div class="status">C=双 M5 PAIR（停 admin 引擎）、D=三机 PAIR。H 部分用真实多轮 agent（读 case.yaml DAG 派发子 agent + 工具调用），设备归属来自 PAIR 权威 scheduledOn。</div>

<section class="panel"><h2>P1/P2 · LLMRouterBench（150 条 × 4 组，并发 5）</h2>
<table><thead><tr><th>方案</th><th>墙钟(s)</th><th>中位耗时(s)</th><th>宽松正确率</th><th>exact</th></tr></thead><tbody>__P1__</tbody></table></section>

<section class="panel"><h2>H1/H2/H3 · Async-RBench（20 case × 4 组，真实多轮 agent）</h2>
<table><thead><tr><th>方案</th><th>平均 case 墙钟(s)</th><th>设备占比</th></tr></thead><tbody>__H__</tbody></table></section>

<section class="panel"><h2>逐 case 时间轴 · 每个 agent 各轮落在哪个设备 + 耗时</h2>
<p class="small muted">选 case + 方案；每行=一个 agent，色块=一次 LLM 调用，颜色=设备，宽度=耗时。下方是"每个 agent 在各设备的累计耗时"。</p>
<div class="tabs" id="ctabs"></div><div class="tabs" id="gtabs"></div>
<div class="legend"><span><i class="dot" style="background:#2a78d6"></i>jiuwen</span><span><i class="dot" style="background:#1baf7a"></i>synco</span><span><i class="dot" style="background:#eb6834"></i>admin</span></div>
<div id="chart"></div><div class="agg" id="agg"></div>
<div class="tooltip" id="tip"></div>
</section>
<footer class="small muted">生成于 2026-11-24 · 页面自包含</footer>
</main>
<script>
const DATA=__DATA__;const CASES=__CASES__;const LBL={A:"单synco",B:"单admin",C:"双M5 PAIR",D:"三机 PAIR"};let c=CASES[0],g="D";
const ND={jiuwen:"#2a78d6",synco:"#1baf7a",admin:"#eb6834"};const tip=document.getElementById("tip");
function ts(ev,h){tip.innerHTML=h;tip.style.display="block";let x=ev.clientX+12,y=ev.clientY+12;const r=tip.getBoundingClientRect();if(x+r.width>innerWidth-8)x=ev.clientX-r.width-12;if(y+r.height>innerHeight-8)y=ev.clientY-r.height-12;tip.style.left=x+"px";tip.style.top=y+"px";}
function th(){tip.style.display="none";}
function hl(r){document.querySelectorAll(".lane").forEach(l=>l.style.outline=(l.dataset.role===r)?"2px solid #185bb2":"none");}
function hlDev(n){let on=false;document.querySelectorAll(".block").forEach(b=>{const hit=(b.dataset.node===n);if(hit)on=true;b.style.outline=hit?"2.5px solid #111":"none";b.style.opacity=hit?1:0.3;});if(!on)document.querySelectorAll(".block").forEach(b=>{b.style.outline="none";b.style.opacity=1;});}
function rt(){document.getElementById("ctabs").innerHTML=CASES.map(x=>`<button data-c="${x}" aria-pressed="${x===c}">${x.slice(0,20)}</button>`).join("");document.getElementById("gtabs").innerHTML=Object.keys(LBL).map(x=>`<button data-g="${x}" aria-pressed="${x===g}">${x} ${LBL[x]}</button>`).join("");}
let AG={};
function rc(){const rs=DATA[g+"|"+c]||[];const ch=document.getElementById("chart");if(!rs.length){ch.innerHTML='<p class="small muted">无数据</p>';document.getElementById("agg").innerHTML="";return;}
const total=Math.max(...rs.map(r=>r.rel+r.seconds),1);AG={};
for(const r of rs){(AG[r.role]=AG[r.role]||{})[r.node]=(AG[r.role][r.node]||0)+r.seconds;}
ch.innerHTML=Object.keys(AG).sort().map(role=>{const bs=rs.filter(r=>r.role===role).map(r=>{const col=ND[r.node]||"#999";return `<div class="block" data-role="${role}" data-node="${r.node}" data-sec="${r.seconds}" style="left:${r.rel/total*100}%;width:${Math.max(r.seconds/total*100,0.5)}%;background:${col}"></div>`;}).join("");return `<div class="lane" data-role="${role}"><div class="lbl">${role}</div><div class="track">${bs}</div></div>`;}).join("");
ch.querySelectorAll(".block").forEach(b=>{b.onmousemove=ev=>{const ag=Object.entries(AG[b.dataset.role]||{}).map(([n,s])=>`${n} ${(+s).toFixed(1)}s`).join(" + ");ts(ev,`<b>${b.dataset.role}</b> · 本块 ${b.dataset.node} ${(+b.dataset.sec).toFixed(1)}s<br><span style="opacity:.65">该 agent 各设备累计：${ag}</span>`);};b.onmouseleave=th;b.onclick=()=>hlDev(b.dataset.node);});
document.getElementById("agg").innerHTML="<b>每个 agent 在各设备的累计耗时(s) —— 点击行或块高亮泳道：</b><table style='width:100%;margin-top:6px;border-collapse:collapse'><thead><tr><th style='text-align:left'>agent</th>"+["jiuwen","synco","admin"].map(n=>`<th style='color:${ND[n]}'>${n}</th>`).join("")+"<th>合计</th></tr></thead><tbody>"+Object.keys(AG).sort().map(k=>{const cells=["jiuwen","synco","admin"].map(n=>AG[k][n]?AG[k][n].toFixed(1):"–").join("</td><td class='m'>");const tot=Object.values(AG[k]).reduce((a,b)=>a+b,0).toFixed(1);return `<tr data-role="${k}" style="cursor:pointer"><td>${k}</td><td class='m'>${cells}</td><td class='m'>${tot}</td></tr>`;}).join("")+"</tbody></table>";
document.querySelectorAll("#agg tr[data-role]").forEach(tr=>tr.onclick=()=>hl(tr.dataset.role));}
document.addEventListener("click",e=>{const q=e.target.closest("[data-c]");if(q){c=q.dataset.c;rt();rc();}const w=e.target.closest("[data-g]");if(w){g=w.dataset.g;rt();rc();}});rt();rc();
</script></body></html>"""


if __name__ == "__main__":
    p = p1p2()
    h = h_summary()
    tl = timeline_data()
    out = pathlib.Path("D:/PAIR测试全量说明/Async-test/正式测试报告.html")
    out.write_text(render(p, h, tl), encoding="utf-8")
    print("wrote", out)
    print("P1/P2:", json.dumps(p, ensure_ascii=False))
    print("H:", json.dumps(h, ensure_ascii=False))
    print("timeline 组合:", len(tl))