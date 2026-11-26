#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""提取 Async-RBench 全部 200 个 case 的环境要求，生成 Markdown 列表。"""
import pathlib
import re
import yaml
from collections import Counter

CASES = pathlib.Path("D:/Async-RBench/data/async-rbench/cases")
OUT = pathlib.Path("D:/PAIR测试全量说明/Async-RBench-200case-环境要求.md")


def load_yaml(p):
    try:
        return yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}


def parse_dockerfile(p):
    """返回 (base_image, apt_pkgs, pip_pkgs)"""
    if not p.exists():
        return ("", "", "")
    txt = p.read_text(encoding="utf-8")
    base = ""
    apt = ""
    pip = ""
    for line in txt.splitlines():
        s = line.strip()
        if s.upper().startswith("FROM "):
            base = s[5:].strip()
        if "apt-get install" in s:
            apt = re.sub(r".*apt-get install\s*-y\s*", "", s).strip()
        if s.startswith("RUN pip install") or "pip install" in s:
            pip = re.sub(r".*pip install\s*", "", s).strip()
        # 处理多行 apt/echo 包名
    return (base, apt, pip)


def parse_compose(p):
    """返回 services 描述"""
    if not p.exists():
        return ""
    d = load_yaml(p)
    svcs = d.get("services", {}) or {}
    parts = []
    for name, cfg in svcs.items():
        image = cfg.get("image", "") or cfg.get("build", "")
        ports = cfg.get("ports", [])
        ports_s = ",".join(str(x) for x in ports) if ports else ""
        s = name
        if image:
            s += "(%s)" % (image if isinstance(image, str) else "build")
        if ports_s:
            s += "[" + ports_s + "]"
        parts.append(s)
    return " ; ".join(parts)


def extract(case_dir):
    public = load_yaml(case_dir / "public" / "case.yaml")
    task = load_yaml(case_dir / "task" / "task.yaml")
    base, apt, pip = parse_dockerfile(case_dir / "task" / "Dockerfile")
    compose = parse_compose(case_dir / "task" / "docker-compose.yaml")
    ws = public.get("workstreams", []) or []
    src = public.get("source_tasks", []) or []
    return {
        "id": public.get("case_id") or case_dir.name,
        "title": (public.get("title") or "")[:60],
        "category": task.get("category") or "",
        "difficulty": task.get("difficulty") or "",
        "tags": ",".join(task.get("tags", []) or []),
        "parser": task.get("parser_name") or "",
        "base": base,
        "apt": apt,
        "pip": pip,
        "compose": compose,
        "n_ws": len(ws),
        "ws_ids": ",".join(w.get("id", "") for w in ws),
        "src_bench": ",".join(s.get("benchmark", "") for s in src),
    }


def main():
    rows = []
    for d in sorted(CASES.iterdir()):
        if not d.is_dir():
            continue
        rows.append(extract(d))

    lines = []
    lines.append("# Async-RBench 200 个 case 环境要求拆解\n")
    lines.append("> 字段说明：基础镜像=Dockerfile FROM；系统包=apt-get install；Python包=pip install；服务=compose 服务(镜像)[端口]；子任务=workstream 数。\n")

    # 概览
    cats = Counter(r["category"] for r in rows)
    diffs = Counter(r["difficulty"] for r in rows)
    bases = Counter(r["base"] for r in rows)
    lines.append("## 概览\n")
    lines.append("- 总 case 数：**%d**" % len(rows))
    lines.append("- 类别分布：%s" % "；".join("%s %d" % (k, v) for k, v in cats.most_common()))
    lines.append("- 难度分布：%s" % "；".join("%s %d" % (k, v) for k, v in diffs.most_common()))
    lines.append("- 基础镜像分布：%s" % "；".join("%s %d" % (k, v) for k, v in bases.most_common()))
    lines.append("")

    # 明细表
    lines.append("## 逐 case 明细\n")
    hdr = "| # | case_id | 类别 | 难度 | 基础镜像 | 系统包 | Python 包 | 服务[端口] | 子任务 | 上游 |"
    sep = "|---|---|---|---|---|---|---|---|---|---|"
    lines.append(hdr)
    lines.append(sep)
    for i, r in enumerate(rows, 1):
        def c(x):
            return (x or "").replace("|", "\\|").replace("\n", " ")[:80]
        lines.append("| %d | %s | %s | %s | %s | %s | %s | %s | %d | %s |" % (
            i, c(r["id"]), c(r["category"]), c(r["difficulty"]), c(r["base"]),
            c(r["apt"]), c(r["pip"]), c(r["compose"]), r["n_ws"], c(r["src_bench"])))
    lines.append("")

    # 标签统计
    tagc = Counter()
    for r in rows:
        for t in (r["tags"] or "").split(","):
            if t.strip():
                tagc[t.strip()] += 1
    lines.append("## 标签统计\n")
    lines.append("；".join("%s(%d)" % (k, v) for k, v in tagc.most_common()))
    lines.append("")

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("wrote", OUT, "| cases:", len(rows))


if __name__ == "__main__":
    main()
