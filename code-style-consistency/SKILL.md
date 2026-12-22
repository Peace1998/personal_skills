---
name: code-style-consistency
description: Use this skill whenever the user asks Claude to add, extend, or modify code inside an existing codebase or file (not writing a brand-new project from scratch), and they want the new code to match the existing style — naming conventions, comment density, error handling, code organization, and dependency usage. Trigger this even if the user doesn't explicitly say "match the style" but the request implies working within an existing file/module/project (e.g. "add a function to this file", "implement X in this module", "extend this class"). Also trigger if the user explicitly asks to "保持原有代码风格/结构" or "match existing code style".
---

# Code Style Consistency

When adding or modifying code inside an existing codebase, the goal is for the new code to read as if it were written by the same author as the surrounding code — not to apply Claude's own default style preferences.

**Specialization:** if the target is C++ inside this workspace's `src/agent` (or the task says to match that package), defer to the `agent-cpp-style` skill — it has the package's full formatting contract, the pinned docker clang-format command, and the `code-review.md` quality gates. Use this skill for everything else.

## Workflow

### Step 1 — Read and analyze existing code before writing anything

Before writing any new code, read the relevant existing file(s) (and a couple of neighboring files if useful) and extract the concrete style rules being used:

- **Naming conventions**: camelCase vs snake_case vs PascalCase, variable/function prefixes, abbreviation habits
- **Comment style**: language (e.g. Chinese vs English), density (every function? only complex logic?), docstring format
- **Error handling pattern**: exceptions vs return codes, logging conventions, how errors are surfaced
- **Code organization**: function length/granularity, file/module structure, where new code should physically live
- **Dependency habits**: only use libraries already imported elsewhere in the project; don't introduce new ones without a clear reason
- **Formatting details**: indentation, quote style, line length, import ordering

### Step 2 — State a short style summary before coding (for non-trivial tasks)

For anything beyond a one-line change, briefly summarize (3-5 bullets) the style patterns detected, so the user can correct any misread before code is generated. Keep this short — a few bullets, not an essay.

### Step 3 — Write the new code following those rules

Constraints to apply by default:

- Match naming, comment density, and error-handling pattern found in Step 1
- **Write code comments in short, clear Chinese** regardless of the neighboring file's language.
  Keep them minimal and explain intent or constraints, not what the code already says
- Do **not** rename, reorder, reformat, or "improve" existing code that isn't part of the requested change, even if it looks improvable
- Do **not** introduce new third-party dependencies unless the task requires it and none of the existing dependencies cover it — call this out explicitly if it happens
- Do **not** run compilation or build commands and do **not** add or update unit tests by default; perform these only when the user explicitly requests them
- Keep the change scoped to what was asked; resist the urge to refactor adjacent code
- **Prefer business-layer and protocol-layer changes.** For non-architecture work, avoid
  modifying low-level architecture or core logic; if such a change is genuinely required,
  confirm with the user before implementing it
- If the existing code has inconsistent style in different places, default to whichever pattern is used in the most similar/nearby existing code
- **For languages with a project-pinned formatter (`.clang-format`, `.prettierrc`, …), verify
  mechanically instead of by eye.** Run the formatter on the touched files as a final check.
  Use the project's *pinned* formatter when one exists — a pre-commit rev, CI docker image
  digest, or vendored binary — because a local binary of a different version can silently
  produce different output. Example (this workspace's `src/agent` pins clang-format v20 via a
  docker mirror image while the host binary is v18):

  ```bash
  docker run --rm -v "$PWD":/workspace -w /workspace \
    harbor.qomolo.com/mirrors/clang-format@sha256:2058b929b5393a645af006aa2632dd71c158d22e060554a95afd97f468c4badd \
    clang-format -style=file -i <path/relative/to/repo/touched_file.cpp>
  ```

  Then inspect the diff: if the formatter changed your code, that is a drafting error — re-read
  the local style rules from Step 1 and fix the source until the formatter is a no-op.

### Step 4 — Briefly confirm which conventions were followed

After producing the code, add a short note (1-3 lines) on which style conventions were matched (e.g. naming, error handling, comment style) so the user can verify at a glance — no need to restate the whole style summary from Step 2.

## For long-running / multi-turn projects

If this is part of an ongoing coding project (e.g. in Claude Code, or a long chat), suggest capturing the detected style rules in a persistent project convention file (like `CLAUDE.md`, `.cursorrules`, or a `CONTRIBUTING.md` section) so they don't need to be re-derived every turn. Offer this rather than doing it unprompted, since not every user wants an extra file.

## Prompt template (for user-facing suggestions, or when asked how to phrase requests to an AI)

If the user is asking how to *prompt* an AI (any AI, not just Claude) to preserve code style — rather than asking Claude to do the coding directly — offer this template:

```
请阅读以下现有代码，理解其风格（命名、注释、结构、错误处理方式）。
[粘贴代码片段]

接下来我需要新增功能：[需求描述]

要求：
- 新代码风格必须与上述代码保持一致
- 不要修改/重构现有代码
- 不引入新依赖（除非必要，并说明原因）
- 完成后简要说明你遵循了哪些风格约定
```
