---
name: clang-format-style
description: Apply the project's canonical clang-format contract (Google-derived, 2-space indent, 80-column limit, attached braces, left-bound pointers, Regroup include ordering) when writing, reviewing, or formatting C++ code, or when a .clang-format file must be created or checked. Use when the user asks for clang-format requirements/rules, wants code to match this formatting contract, or needs the exact configuration reproduced. If the target repo already ships its own .clang-format, that checked-in file wins.
---

# clang-format Style Contract

**Scope:** C++ code governed by this contract. The authoritative configuration is
[references/clang-format.yaml](references/clang-format.yaml). Read it before formatting or
reproducing the config. Copy it verbatim — do not "simplify" it and do not add a base style.

## Configure

- To adopt the contract in a project, copy `references/clang-format.yaml` to the repo root as
  `.clang-format`. Keep every key exactly as written: the config deliberately enumerates options
  instead of relying on `BasedOnStyle` (the Google line is commented out).
- Use the repo's pinned clang-format version. A different major version can format differently;
  the config file alone does not pin the binary.
- Repo precedence: if the target tree already has a `.clang-format`, that file is authoritative.
  In `src/agent` the checked-in file is Google base / 2-space / **100** columns, which differs
  from this contract's 80-column limit — do not apply the 80 limit there unless the user adopts it.

## Observable rules (write code already matching them)

These follow from the config; apply them while composing code, not as a post-hoc `-i` fix.

- **Indent:** 2 spaces per level, never tabs (`IndentWidth: 2`, `UseTab: Never`, `TabWidth: 8`
  for tab rendering). Class access modifiers sit one column left (`AccessModifierOffset: -1`).
  `case` labels are indented inside `switch` (`IndentCaseLabels: true`), and `goto` labels too.
  Namespaces are not indented (`NamespaceIndentation: None`) and close with a matching comment
  (`FixNamespaceComments: true`), e.g. `}  // namespace qpilot`.
- **Width:** 80 columns (`ColumnLimit: 80`). Wrap rather than exceed.
- **Braces:** attach to the same line (`BreakBeforeBraces: Attach`), never indented. Use
  `} else {` and `} else if (...) {` on one line. Empty body is `{}` (`SpaceInEmptyBlock: false`).
  Blocks are never collapsed onto one line (`AllowShortBlocksOnASingleLine: Never`).
- **Operators:** binary operators stay at the end of the broken line
  (`BreakBeforeBinaryOperators: None`); `?` and `:` start the continuation line
  (`BreakBeforeTernaryOperators: true`).
- **Calls:** arguments align under the opening paren (`AlignAfterOpenBracket: Align`) with
  bin-packing allowed (`BinPackArguments/Parameters: true`). Other continuations indent 4
  (`ContinuationIndentWidth: 4`). A multi-line string literal always starts on its own line
  (`AlwaysBreakBeforeMultilineStrings: true`).
- **Pointers/references:** left-bound (`PointerAlignment: Left`): `const T* p`, `const T& r`.
  `DerivePointerAlignment: true` also lets existing files keep the style they already use; use
  left-bound for new files.
- **Constructors / inheritance:** initializer lists break before the colon
  (`BreakConstructorInitializers: BeforeColon`), indent 4, each initializer on its own line when
  broken (`ConstructorInitializerAllOnOneLineOrOnePerLine: true`), with a space before the colon
  (`SpaceBeforeCtorInitializerColon: true`). Inheritance lists break before the colon
  (`BreakInheritanceList: BeforeColon`), with a space before it.
- **Short forms:** functions and lambdas may stay on one line when they fit
  (`AllowShortFunctionsOnASingleLine: All`, `AllowShortLambdasOnASingleLine: All`); an `if`
  stays on one line only without an `else` (`WithoutElse`) and only when its body is a bare
  statement — a brace block is never collapsed (`AllowShortBlocksOnASingleLine: Never`); loops
  may stay on one line.
- **Includes:** blocks are regrouped and sorted (`IncludeBlocks: Regroup`, `SortIncludes: true`).
  Category order by priority: C system headers `<*.h>` (priority 1) first, then other angle
  includes — `<ext/...>` and `<.*` (priority 2) — then quoted local/project includes
  (priority 3). A file named `*_test.cpp` / `*-unittest.cpp` keeps itself as the main header
  (`IncludeIsMainRegex`). `using` declarations are sorted (`SortUsingDeclarations: true`).
  Preprocessor directives are not indented (`IndentPPDirectives: None`).
- **Comments:** line comments are reflowed (`ReflowComments: true`); trailing comments are
  separated by 2 spaces (`SpacesBeforeTrailingComments: 2`); `IWYU pragma:` comments stay at
  column 0 (`CommentPragmas`).
- **Spacing:** no space after C-style cast (`(int)x`) or logical not (`!flag`); spaces around
  assignment operators; space before the template keyword; no spaces inside `()`/`[]`/`<>`;
  range-for colon spaced (`for (const auto& x : xs)`); brace-init lists are compact
  (`Cpp11BracedListStyle: true`).
- **Empty lines:** at most one consecutive (`MaxEmptyLinesToKeep: 1`); none at the start of a
  block (`KeepEmptyLinesAtTheStartOfBlocks: false`).
- **Standard:** `Auto` — clang-format does not impose a language standard; follow the repo's.

## Apply

1. Format only touched files. Never opportunistically reformat unrelated code.
2. Format with the project config (run from the repo root):

   ```bash
   clang-format -style=file -i path/to/file.cpp
   ```

   With no `.clang-format` in the tree but this contract in effect, point at the file with
   clang-format's `file:<path>` syntax:

   ```bash
   clang-format -style=file:/path/to/clang-format.yaml -i path/to/file.cpp
   ```

3. Verify without rewriting (nonzero exit means not format-clean; `--dry-run` needs
   clang-format ≥ 10):

   ```bash
   clang-format -style=file --dry-run --Werror path/to/file.cpp
   ```

## Relationship to other skills

- `agent-cpp-style`: package-specific conventions for `src/agent`, including its own 100-column
  `.clang-format` and the docker-pinned clang-format version. Repo config wins over this contract.
- `code-style-consistency`: naming, comment density, organization, and dependency usage — the
  non-formatting half of "match the existing style".
