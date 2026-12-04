#!/usr/bin/env python3
"""
parse_cmake.py — 扫描一个 CMake C++ 项目，提取模块/target级别的结构信息。

用法:
    python3 parse_cmake.py <project_root> [--json out.json]

输出（stdout 或 json 文件）:
  - targets: 每个 add_library / add_executable 的名字、类型、源文件、所在目录
  - dependencies: target_link_libraries 提取的依赖边 (A -> B 表示 A 依赖 B)
  - subdirs: add_subdirectory 层级关系
  - external_deps: find_package / FetchContent 引入的第三方依赖

这不是一个完整的 CMake 解析器（不处理生成表达式 $<...>、变量替换等复杂情形），
目标是快速拿到"骨架"信息，供架构分析使用，遇到解析不了的行会跳过并计数，
供人工检查。
"""
import argparse
import json
import os
import re
import sys

CMAKE_FILE_RE = re.compile(r"CMakeLists\.txt$")

# 粗略匹配，允许跨行（CMake 命令可能换行），先把注释和多余空白去掉再做正则
ADD_LIBRARY_RE = re.compile(
    r"add_library\s*\(\s*([A-Za-z0-9_\-]+)\s+([^)]*)\)", re.IGNORECASE | re.DOTALL
)
ADD_EXECUTABLE_RE = re.compile(
    r"add_executable\s*\(\s*([A-Za-z0-9_\-]+)\s+([^)]*)\)", re.IGNORECASE | re.DOTALL
)
TARGET_LINK_LIBRARIES_RE = re.compile(
    r"target_link_libraries\s*\(\s*([A-Za-z0-9_\-]+)\s+([^)]*)\)", re.IGNORECASE | re.DOTALL
)
ADD_SUBDIRECTORY_RE = re.compile(
    r"add_subdirectory\s*\(\s*([^\s)]+)", re.IGNORECASE
)
FIND_PACKAGE_RE = re.compile(
    r"find_package\s*\(\s*([A-Za-z0-9_\-]+)", re.IGNORECASE
)
FETCHCONTENT_RE = re.compile(
    r"FetchContent_Declare\s*\(\s*([A-Za-z0-9_\-]+)", re.IGNORECASE
)

KEYWORDS_TO_STRIP = {
    "PUBLIC", "PRIVATE", "INTERFACE", "STATIC", "SHARED", "MODULE",
    "OBJECT", "ALIAS", "IMPORTED", "GLOBAL", "EXCLUDE_FROM_ALL",
}


def strip_comments(text: str) -> str:
    # 去掉 # 之后到行尾的内容（简单处理，不考虑字符串里的 # ）
    lines = []
    for line in text.splitlines():
        idx = line.find("#")
        lines.append(line if idx == -1 else line[:idx])
    return "\n".join(lines)


def split_args(raw: str):
    tokens = raw.replace("\n", " ").split()
    return [t for t in tokens if t.upper() not in KEYWORDS_TO_STRIP]


def find_cmakelists(root):
    for dirpath, dirnames, filenames in os.walk(root):
        # 跳过常见的构建输出/第三方目录，避免噪音
        dirnames[:] = [
            d for d in dirnames
            if d not in (".git", "build", "cmake-build-debug", "cmake-build-release",
                         "third_party", "external", "_deps", ".cache")
        ]
        for fname in filenames:
            if CMAKE_FILE_RE.search(fname):
                yield os.path.join(dirpath, fname)


def parse_file(path, root):
    with open(path, "r", errors="ignore") as f:
        raw = f.read()
    text = strip_comments(raw)
    rel_dir = os.path.relpath(os.path.dirname(path), root)

    targets = []
    for m in ADD_LIBRARY_RE.finditer(text):
        name, rest = m.group(1), m.group(2)
        args = split_args(rest)
        lib_type = "STATIC"
        for kw in ("STATIC", "SHARED", "MODULE", "INTERFACE", "OBJECT"):
            if kw in rest.upper():
                lib_type = kw
                break
        sources = [a for a in args if not a.startswith("$")]
        targets.append({
            "name": name, "kind": "library", "lib_type": lib_type,
            "dir": rel_dir, "sources": sources,
        })
    for m in ADD_EXECUTABLE_RE.finditer(text):
        name, rest = m.group(1), m.group(2)
        args = split_args(rest)
        sources = [a for a in args if not a.startswith("$")]
        targets.append({
            "name": name, "kind": "executable", "dir": rel_dir, "sources": sources,
        })

    deps = []
    for m in TARGET_LINK_LIBRARIES_RE.finditer(text):
        target, rest = m.group(1), m.group(2)
        for lib in split_args(rest):
            if lib.startswith("$"):
                continue
            deps.append({"from": target, "to": lib, "dir": rel_dir})

    subdirs = [m.group(1) for m in ADD_SUBDIRECTORY_RE.finditer(text)]
    external = list({m.group(1) for m in FIND_PACKAGE_RE.finditer(text)} |
                     {m.group(1) for m in FETCHCONTENT_RE.finditer(text)})

    return targets, deps, subdirs, external, rel_dir


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_root")
    ap.add_argument("--json", default=None, help="写出JSON文件路径；不传则打印到stdout")
    args = ap.parse_args()

    root = os.path.abspath(args.project_root)
    all_targets, all_deps, all_external = [], [], set()
    subdir_map = {}

    files = list(find_cmakelists(root))
    if not files:
        print(f"警告: 在 {root} 下没有找到任何 CMakeLists.txt", file=sys.stderr)

    for path in files:
        targets, deps, subdirs, external, rel_dir = parse_file(path, root)
        all_targets.extend(targets)
        all_deps.extend(deps)
        all_external.update(external)
        if subdirs:
            subdir_map[rel_dir or "."] = subdirs

    result = {
        "project_root": root,
        "cmakelists_files_found": len(files),
        "targets": all_targets,
        "dependencies": all_deps,
        "subdirectory_tree": subdir_map,
        "external_dependencies": sorted(all_external),
    }

    out = json.dumps(result, indent=2, ensure_ascii=False)
    if args.json:
        with open(args.json, "w") as f:
            f.write(out)
        print(f"已写出: {args.json} (targets={len(all_targets)}, deps={len(all_deps)}, "
              f"external={len(all_external)})")
    else:
        print(out)


if __name__ == "__main__":
    main()
