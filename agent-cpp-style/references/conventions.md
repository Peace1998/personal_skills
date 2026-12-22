# `src/agent` Conventions

## Source Layout

- Keep public headers under `include/agent/<module>/`.
- Keep implementations under `src/<module>/` and unit tests under `src/<module>/test/`.
- Use snake_case filenames. Keep test names as `*_test.cpp` or `test_*.cpp`.
- Treat `src/agent` as its own nested Git repository for status, diff, history, and commits.

## Formatting and C++

- Compile as C++17.
- Use the package `.clang-format`: Google base style, 2-space indentation, and 100-column limit.
- **Generate code that already matches `clang-format` output.** Do not write loosely formatted code
  and rely on `clang-format -i` to fix it afterward; run it only as a final verification step on
  touched files (see the `agent-cpp-style` skill). Treat
  `src/agent/src/behavior/bt/common/load_recognition_state_processor.cpp` as a canonical
  formatting model (verified format-clean against the pinned clang-format).
- **Run the repo's pinned clang-format, not the host binary.** The host `/usr/bin/clang-format`
  is v18; the repo pre-commit/CI pins v20 via a docker mirror image (digest-pinned). Different
  versions can format differently, so the docker image is the authoritative check. Run from the
  `src/agent` repo root with paths relative to it:

  ```bash
  docker run --rm -v "$PWD":/workspace -w /workspace \
    harbor.qomolo.com/mirrors/clang-format@sha256:2058b929b5393a645af006aa2632dd71c158d22e060554a95afd97f468c4badd \
    clang-format -style=file -i src/behavior/bt/common/load_recognition_state_processor.cpp
  ```

  Several touched files may follow `-i` in one invocation.
- Let `clang-format` decide wrapping, braces, include sorting, and pointer/reference spacing.

### Formatting contract

The package `.clang-format` (Google base, `IndentWidth: 2`, `ColumnLimit: 100`) resolves to the
observable rules below. Match them while writing so the generated code is already conformant:

- Indent with 2 spaces, never tabs. Each nested block adds 2 spaces. Note the `.clang-format`
  header comment says "4 columns indentation" but `IndentWidth: 2` controls; treat the comment as
  stale.
- Wrap at 100 columns. Break long signatures, calls, and expressions across lines rather than
  widening the column limit.
- Place the opening brace on the same line as the function signature or control keyword:
  `void f() {`, `if (...) {`, `for (...) {`. Write `} else {` and `} else if (...) {` on one
  line. An empty body is `{}`.
- Bind pointers and references to the type (left), matching `PointerAlignment: Left`:
  `const std::string& name`, `const LoadRecognitionDetector::Result& result`, `const T* p`.
- Bind `auto` refs the same way: `const auto& vehicle_data = ...;`, `auto& in_data = ...;`.
  Prefer `const auto&` for ref bindings and `auto` for values.
- Do not indent inside `namespace` blocks. Open as `namespace qpilot {` and close with a matching
  comment `}  // namespace qpilot`. For anonymous namespaces: `namespace {` … `}  // namespace`.
- Keep project includes in the `#include "agent/..."` form and preserve the surrounding
  include-group structure; let `clang-format` sort within groups.
- Break binary operators at end of line (the operator stays on the line being broken from):
  `if (result.overweight && !overweight_active) {`, `... != 0 &&`.
- Align call-argument continuation under the opening paren; use continuation indent for
  assignment and boolean-expression continuations.
- Keep `//` line comments aligned with the surrounding code. Write code comments in concise,
  clear Chinese; keep them short and only where intent is not obvious from the code.
- Use `#pragma once` where neighboring public headers do.
- Use PascalCase for types and `UPPER_SNAKE_CASE` for constants when repository instructions
  require them. Follow applicable repository instructions for new function and variable names.
- Preserve legacy API spellings. Do not perform opportunistic naming cleanup.

## Implementation Practices

- Prefer `const` and references when they clarify ownership and avoid copies.
- Prefer simple, explicit state logic over multi-state machinery. If variants differ only in a
  parameter, compute it once on entry from the current input and reuse the same state/helper;
  avoid extra enum values, ad-hoc flags, and mid-state switching between equivalent branches.
  Normalize stale/invalid input to an existing fallback category and reuse its branch instead of
  writing a parallel branch.
- Split dense per-frame updates or condition calculations into small anonymous-namespace
  helpers with descriptive names, and keep comments explicit about which condition is meant.
- Prefer RAII, standard smart pointers, and scoped locks over manual resource management.
- Keep critical sections narrow, preserve lock ordering, and make worker-thread shutdown explicit.
- Validate pointers, indices, message fields, state transitions, timing assumptions, and partial
  failure paths relevant to the change.
- Use the existing Agent logging macros and `fmt::format` pattern in code paths that already use
  them; do not introduce a second logging style.
- Do not silently change protocol fields, behavior-tree ports, configuration keys, message
  semantics, or dependency versions.

## CMake and Dependencies

- Preserve each module's `MODULE_NAME`, `find_package`, target visibility, include directories,
  and `target_link_libraries` organization.
- Add tests through the module's existing `BUILD_UNIT_TESTS` block and
  `gtest_discover_tests` pattern.
- Keep dependency versions in `DEPENDENCE.yml`; preserve key ordering and two-space YAML
  indentation.
- Assume Baize/Qomolo packages and `/opt/ros/foxy` may be environment-provided. Report missing
  dependencies instead of replacing them with unrelated substitutes.

## Validation Selection

**Never execute cmake configure/build/install yourself.** Generate the exact command block and
hand it to the user to run — the runtime container has been OOM-frozen by builds before, and
`-j2` in the container build command is deliberate. Continue only after the user reports the
result. The verified container build/test blocks (including the full `LD_LIBRARY_PATH` for unit
tests) are in the `qthd-runtime-ops` skill's `references/commands.md` §8; use them verbatim.

- Run a focused CTest regex for a local change when a build directory already exists:

  ```bash
  ctest --test-dir build/agent -R '<test-pattern>' --output-on-failure
  ```

- Run the full Agent configure/build/test sequence (handed to the user) for cross-module or
  public-interface changes.
- For behavior-tree XML, run:

  ```bash
  python3 src/agent/ci_script/check_bt_xml.py <affected-bt-directory>
  ```

- Select the relevant script in `src/agent/regression_test/scripts/` for runtime behavior-tree
  changes. Inspect the script before executing it because it may require ROS, containers, vehicle
  services, or other external runtime state.

## Change Hygiene

- Inspect `git -C src/agent status --short` before and after work.
- Preserve user changes in a dirty worktree and avoid touching unrelated files.
- Do not hand-edit generated top-level outputs such as `build/`, `install/`, `logs/`, `csv/`, or
  `qfile/` unless explicitly requested.
- Keep generated dependency updates separate from source changes when commits are requested.
