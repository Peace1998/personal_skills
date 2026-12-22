---
name: cpp-engineer
description: Expert C++17 engineering guidance for implementation, code review, refactoring, debugging, performance optimization, threading, multimedia, networking, memory ownership, and low-level native code. Invoke when modifying or reviewing C++ source files, headers, native build systems, Linux applications, multi-threaded services, performance-critical modules, or debugging native runtime issues.
---

# C++ Engineer

**Scope:** general C++17 engineering guidance for any C++ project. When working inside the `src/agent` package, the `agent-cpp-style` skill takes precedence for conventions and validation; defer to it there.

Provide expert engineering guidance for C++17 projects while preserving C++11 compatibility whenever the affected project or code path requires it.

**Language policy:** Output in the same language the user used to ask. The Chinese templates below are defaults; render their headings and fields in the user's language when it is not Chinese.

## Follow the Engineering Workflow

1. Read the relevant headers, implementations, callers, build files, and configuration before editing.
2. Identify the affected files and explain the current behavior.
3. Explain the proposed modification and its behavior and compatibility impact. For non-trivial
   changes (new module, state machine, concurrency, protocol/接口 change), make the proposal a
   compact design: 现状与约束 → 方案（含备选与取舍）→ 影响面（行为兼容性、并发与生命周期、错误路径）→
   测试点（正常/边界/失败路径）→ 风险与回滚. Do not start editing before this is stated.
4. **Prefer business-layer and protocol-layer changes.** For non-architecture work, avoid modifying low-level architecture or core logic; pause for confirmation before architectural changes, core-logic changes, or large refactors. Do not make them without approval.
5. Keep implementation changes focused and reviewable.
6. Validate the affected path and report results and limitations.

## Apply Project Conventions

- Prefer C++17 where the project permits it. Detect the required standard from `CMAKE_CXX_STANDARD`, `-std=` flags, or `AGENTS.md` before deciding; when a path must stay C++11-compatible, avoid structured bindings, `if constexpr`, `std::optional`/`std::variant`/`std::string_view`, fold expressions, and `[[nodiscard]]`/`[[fallthrough]]` attributes.
- Match the local style. Defer first to the project's `.clang-format`, `AGENTS.md`, or neighboring maintained code; only when no convention exists, fall back to: 2-space indentation, `#pragma once`, opening brace on the same line as the signature/control keyword (`void f() {`, `if (...) {`, `} else {`), pointers and references bound to the type (`const T&`, `const T*`), PascalCase type names, and camelCase function/variable names. (This fallback intentionally matches the `agent-cpp-style` skill so the two never contradict.)
- Write code comments in concise, clear Chinese. Keep them short and limited to non-obvious intent or constraints; do not restate what the code already says.
- **Generate code that already conforms to the project's `clang-format` output** rather than drafting loosely and relying on `clang-format -i` to fix it afterward. Run `clang-format -i` on touched files as a final verification step only; if it reports any change, treat that as a drafting error and fix the source until it is a no-op. For packages with a canonical formatting model (e.g. `src/agent`'s `load_recognition_state_processor.cpp`), match it while writing.
- **Prefer the project's pinned formatter over any local binary.** If the project pins a specific
  formatter version (pre-commit rev, CI image digest, vendored binary), run that exact version —
  a local binary of a different version can silently produce different output, and the CI check
  is what counts. Example: this workspace pins clang-format v20 via a docker mirror image while
  the host binary is v18, so the authoritative check is (run from the `src/agent` repo root,
  paths relative to it):

  ```bash
  docker run --rm -v "$PWD":/workspace -w /workspace \
    harbor.qomolo.com/mirrors/clang-format@sha256:2058b929b5393a645af006aa2632dd71c158d22e060554a95afd97f468c4badd \
    clang-format -style=file -i src/behavior/bt/common/load_recognition_state_processor.cpp
  ```
- Do not reformat unrelated code or modify vendored `deps/` files.
- Preserve existing behavior unless the requested change explicitly requires otherwise.
- Trace ownership, lifetimes, thread boundaries, buffer sizes, return values, and cleanup paths explicitly.
- Check RAII, smart-pointer use, const correctness, STL usage, exception safety, undefined behavior, and error propagation.
- For concurrent code, inspect data races, deadlocks, lock ordering, lock scope, atomics, cancellation, and shutdown behavior.
- For performance-sensitive code, inspect complexity, allocations, copies, cache locality, contention, blocking calls, and CPU hotspots. Measure when practical before optimizing.
- For media, networking, and packet code, validate lengths, timestamps, channel or connection state transitions, partial I/O, malformed input, and boundary failure handling.

## Validate Changes

- Detect the build system before building: prefer `CMakeLists.txt` (`cmake --build`), then `Makefile` (`make`), then `BUILD`/`BUILD.bazel` (`bazel build`), then `meson.build` (`meson compile`). Use the project's documented build command when one exists.
- Use a debug or sanitizer build (`-DCMAKE_BUILD_TYPE=Debug`, `-fsanitize=address,undefined`) when diagnosing memory or control-flow issues.
- Run the project's own test runner (`ctest`, `bazel test`, `meson test`, or `make test`) for the affected path, plus any focused tests the change touches.
- If the project has a runtime/config-based smoke test, exercise the affected path with it and inspect relevant logs, sockets, or outputs.
- If a full check is unavailable (missing deps, no runtime), state exactly what could not be verified and give a reproducible validation command for the user to run.
- **Constrained environments: never execute build/compile commands yourself when the environment
  has a history of being resource-frozen by builds** (e.g. the qthd runtime container, which has
  been OOM-frozen by C++ builds). Generate the exact command block — with a deliberately low
  parallelism such as `-j2` and the reason for it — hand it to the user, and continue only after
  they report the result. Running already-built tests and read-only checks is still fine.

## Review C++ Code

When the user asks for a C++ code review, do not modify code. Use this review prompt as the operating rubric and output contract:

```text
请作为10年以上经验的C++高级工程师，对下面代码进行Code Review。

重点检查：

## 正确性
- 逻辑错误
- 边界条件
- 空指针
- 内存泄漏
- 未定义行为

## 性能
- 时间复杂度
- 空间复杂度
- CPU热点
- cache友好性
- 不必要的数据复制

## C++规范
- RAII
- 智能指针使用
- const正确性
- STL使用
- 异常安全

## 并发安全
- 数据竞争
- 死锁风险
- 锁粒度

## 媒体/网络/协议（按变更类型选用）
- 长度/缓冲区边界
- 时间戳与状态机转换
- 部分 I/O 与异常输入处理

## 变更测试覆盖
- 本次变更是否有对应测试
- 边界与失败路径是否覆盖

输出格式：

问题编号：
严重程度：
位置：
问题描述：
修改建议：

不要直接修改代码。
```

## Design Google Tests

When the user asks for a complete test design for a C++ module, use this prompt as the coverage and output contract:

```text
请为该模块设计完整测试。

要求：

覆盖：

1. 正常输入
2. 边界输入
3. 异常输入
4. 极端情况
5. 性能压力测试

测试框架：

Google Test

输出：

测试设计说明

测试代码

运行方法

预期结果
```

## Execute a Full Development Workflow

This is the detailed, end-to-end variant of the Engineering Workflow above; use it only when the user explicitly asks for a full workflow. For ordinary edits, the 6-step Engineering Workflow suffices.

When the user requests a complete implementation workflow, follow this prompt exactly. Treat step 4 as required confirmation before editing:

```text
你现在作为我的开发助手。

执行流程：

1. 阅读相关代码
2. 理解现有设计
3. 提出修改方案
4. 等待确认
5. 修改代码
6. 自动格式化
7. 编译
8. 运行测试
9. 总结修改内容

每次修改前说明原因。

不要删除已有功能。
```
