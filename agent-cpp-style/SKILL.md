---
name: agent-cpp-style
description: Apply the established C++17, CMake, GoogleTest, behavior-tree, formatting, and validation conventions of the src/agent package. Use when implementing, refactoring, reviewing, or testing C++ headers/sources, CMake files, behavior-tree XML, manifests, or regression scripts in src/agent, or when code should intentionally match that package's style. Only invoke when the target is inside src/agent (or the task explicitly asks to match that package); do not invoke for unrelated C++ projects.
---

# Agent C++ Style

**Scope:** src/agent package only. For general C++ engineering guidance outside src/agent (review rubric, test design, full workflow), also consult the `cpp-engineer` skill. Within src/agent, this skill takes precedence.

Keep changes in `src/agent` consistent, focused, and compatible with its nested C++17/CMake
project.

## Change Layer: Business and Protocol First

For non-architecture work, the first principle is to modify business-layer and protocol-layer
code. Avoid changes to low-level architecture or core logic; when such a change is genuinely
required, confirm with the user before implementing it.

## Establish the Local Contract

1. Locate the package root from the target file; do not assume a fixed workspace path.
2. Read the workspace `CLAUDE.md` and `src/agent/code-review.md` (the mandatory review rules), the
   package `.clang-format`, and the nearest related header, implementation, test, and
   `CMakeLists.txt` before editing. There is no `AGENTS.md` in this package — do not go looking
   for one. Read these once per task as design context; for subsequent edits read only the
   `file:line` ranges the change touches rather than re-reading whole files or the package.
3. Resolve conflicts in this order: current user request, repository instructions, executable
   configuration, neighboring maintained code, then general C++ guidance.
4. Treat stale comments and isolated legacy patterns as evidence, not rules. For example,
   `IndentWidth: 2` controls even though the current `.clang-format` comment says four columns.
5. Preserve existing public names and wire formats unless the task explicitly authorizes an API
   or protocol change.

Read [references/conventions.md](references/conventions.md) before changing code or build files.

## Implement Focused Changes

- Use C++17 and preserve the package's public-header/implementation split.
- **Write code that already conforms to the package `clang-format` output.** The canonical model
  is `src/agent/src/behavior/bt/common/load_recognition_state_processor.cpp` (Google base, 2-space indent,
  100-column limit, braces on the same line, pointers/refs bound to the type, unindented
  namespaces with closing comments). See [references/conventions.md](references/conventions.md)
  for the full formatting contract. Do not draft loosely and defer to `clang-format` — generate
  conformant code, then run `clang-format` only as a final verification step.
- Match the surrounding module's namespace, naming, logging, ownership, and error-handling
  patterns. Follow repository instructions for new identifiers; do not rename legacy identifiers
  merely to normalize style.
- Write code comments in concise, clear Chinese. Keep them short and limited to non-obvious
  intent or constraints; do not restate what the code already says. State conditions by name or
  meaning (for example `condition_ok`), never with opaque shorthand like "C 成立".
- **Keep state machines and branching simple.** When several branches differ only by a
  parameter (duration, threshold, level), reuse one state and helper, compute that parameter
  once at entry from the current input, and avoid extra state kinds, flags, or mid-wait
  reclassification branches. Normalize invalid/stale input to a defined fallback category at
  entry and reuse that category's branch instead of duplicating logic.
- Extract cohesive sub-steps (for example streak/counter updates or per-frame condition
  evaluation) into small file-local helpers when they make the main decision path readable;
  do not add indirection for its own sake.
- Prefer RAII and scoped locking. Trace ownership, lifetime, thread shutdown, lock ordering, and
  error propagation when the affected path is concurrent or stateful.
- Do not add or update GoogleTest targets by default. Do this only when the user explicitly
  requests test changes.
- Update the owning module's `CMakeLists.txt` only as required. Preserve target visibility and
  existing Baize/Qomolo dependency patterns.
- Avoid generated `build/`, `install/`, `logs/`, `csv/`, and `qfile/` outputs.

## Format and Validate

1. Verify only touched C/C++ files against the package configuration. Code should already match
   `clang-format` output (see [references/conventions.md](references/conventions.md)); run it to
   confirm, not to draft.

   **Use the repo's pinned docker clang-format, not the host binary.** The repo CI/pre-commit
   pins clang-format v20 (docker mirror image by digest); the host `/usr/bin/clang-format` is v18
   and can silently produce different output. Run from the `src/agent` repo root, paths relative
   to it (multiple files may follow `-i`):

   ```bash
   docker run --rm -v "$PWD":/workspace -w /workspace \
     harbor.qomolo.com/mirrors/clang-format@sha256:2058b929b5393a645af006aa2632dd71c158d22e060554a95afd97f468c4badd \
     clang-format -style=file -i src/behavior/bt/common/load_recognition_state_processor.cpp
   ```

   If it reports any change, that is a drafting error — re-read the formatting contract and fix
   the source, then re-run until it is a no-op. If the image is unavailable (registry
   unreachable), report the formatting as unverified; fall back to the host `clang-format` only
   with an explicit note that its version (18) differs from the pinned one (20).

2. Inspect the diff for unrelated reformatting and revert only changes introduced by the current
   task.
3. **Never execute cmake configure/build/install yourself — generate the exact command block and
   hand it to the user to run** (the runtime container has been OOM-frozen by builds before;
   `-j2` in the container is deliberate, not a typo). Continue only after the user reports the
   result. The verified build/test blocks live in the `qthd-runtime-ops` skill's
   `references/commands.md` §8 — use them verbatim. Non-compile validation (BT XML check, running
   already-built unit tests, regression scripts) may be executed directly when the environment
   supports it.

4. For behavior-tree XML changes, run `src/agent/ci_script/check_bt_xml.py` against the affected
   tree directory and run the relevant regression script under `src/agent/regression_test/scripts/`.
5. Report commands run, results, and unavailable dependencies or tools. Never claim formatting,
   compilation, or tests passed when the command could not run.
6. If a referenced artifact (`CLAUDE.md`, `code-review.md`, `.clang-format`, `check_bt_xml.py`, a
   regression script, or `DEPENDENCE.yml`) is missing, skip that step and report it as unverified
   rather than substituting a different tool.

## Hard Quality Gates (src/agent/code-review.md)

Before declaring a change done, check it against `src/agent/code-review.md`; when reviewing or
flagging violations, cite the rule number explicitly:

1. No adding/deleting files at the repo root of `src/agent`; modifying existing files is fine.
2. Any new config parameter MUST also get a default in `src/agent/profile/99-default.yaml`
   (`profile/` is the default-value source of truth; runtime overrides come from the baize/qprofile
   system).
3. `config/` holds config/material files only — never `.h`/`.cpp` source.
4. Architecture files are maintainer-only (the full list is in `code-review.md` rule 4 —
   `bt_engine*`, `msg_queue_base.h`, `core.h`, `interface.h`, `data_manager_base.h`,
   `manifest_manager.h`, `queue_manager.h`, `static_parser.h`, `flow.h`, `task_manager.h`,
   `workstream.h` and their `.cpp` counterparts). Non-maintainer changes there must be flagged
   "do not merge".
5. `src/agent_agv/include/agent/protocol` is data-structure declarations only.

Also gate on: BT XML passes `check_bt_xml.py`; protocol field spellings, FMS interface version
(`src/agent/fms_interface_version`, currently `1.11`), and public APIs are unchanged unless the
task explicitly authorizes it.

## Review Without Editing

When asked only for review or diagnosis, do not modify files. Report concrete findings first,
ordered by severity, with file and line references. Check correctness, boundaries, undefined
behavior, ownership, concurrency, performance, compatibility, tests, and CMake linkage.

For the structured output schema and review dimensions, reuse the `cpp-engineer` review rubric,
then add src/agent-specific checks: the Hard Quality Gates above (cite `code-review.md` rule
numbers when flagging), CMake target linkage, behavior-tree port/protocol field changes, and
`DEPENDENCE.yml` version consistency.
