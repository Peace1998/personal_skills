#!/usr/bin/env python3
"""
gen_mermaid.py — 把 parse_cmake.py 产出的 JSON 转成 Mermaid graph 代码块，
可直接嵌入 Markdown 报告（GitHub / 大多数 Markdown 渲染器原生支持）。

用法:
    python3 gen_mermaid.py parsed.json [--include-external]

--include-external: 把 find_package/FetchContent 引入的第三方依赖也画进图里
                     （默认不画，避免图太乱；内部模块关系才是架构分析重点）
"""
import argparse
import json
import re


def sanitize(name: str) -> str:
    # Mermaid 节点 ID 不能有 :: 等特殊字符
    return re.sub(r"[^A-Za-z0-9_]", "_", name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json_path")
    ap.add_argument("--include-external", action="store_true")
    args = ap.parse_args()

    with open(args.json_path) as f:
        data = json.load(f)

    targets = {t["name"]: t for t in data["targets"]}
    deps = data["dependencies"]

    lines = ["```mermaid", "graph TD"]

    # 节点：可执行文件用不同形状标出，方便一眼看出入口
    for name, t in targets.items():
        nid = sanitize(name)
        if t["kind"] == "executable":
            lines.append(f'    {nid}(["{name} (exe)"])')
        else:
            lines.append(f'    {nid}["{name}"]')

    seen_external = set()
    for d in deps:
        to = d["to"]
        if to not in targets:
            if not args.include_external:
                continue
            # 外部依赖节点只画一次
            eid = sanitize(to)
            if eid not in seen_external:
                lines.append(f'    {eid}[("{to}")]')
                seen_external.add(eid)
        from_id, to_id = sanitize(d["from"]), sanitize(to)
        lines.append(f"    {from_id} --> {to_id}")

    lines.append("```")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
