---
name: repo-development-quality
description: Use this skill whenever implementing, modifying, refactoring, debugging, or reviewing code in an existing repository. Enforce repository understanding before coding, requirement alignment, minimal and well-bounded changes, verification, and an independent read-only reviewer agent before completion.
---

# Repository Development Quality

## Mission

Deliver the requested behavior with the smallest safe change that fits the existing
architecture. Treat repository understanding, requirement alignment, change boundaries,
verification, and independent review as mandatory development controls.

This skill governs the development process; it does not authorize expanding the requested
scope, changing product behavior, modifying unrelated files, or performing destructive
operations.

## Non-negotiable rules

- **Repository knowledge report is mandatory.** Before implementation, look for an existing
  repository cognition report. If one exists, read it first and use it as the baseline; do not
  repeat full-repository discovery unnecessarily. If none exists, build and save one before
  implementation.
- **Understand before editing.** Do not start implementation based only on the user's
  description, a README, filenames, or a quick directory listing. Establish how the repository
  is structured and how the affected behavior currently works.
- **Broad reading belongs to the design phase only.** Invest in prior knowledge (repository
  report, call chains, tests, similar implementations, relevant docs) while establishing the
  design. Once implementation starts, switch to targeted reading: locate with search, then read
  only the lines needed for the current edit. Do not re-read whole files, whole reports, or
  unrelated modules already understood; keep input token use proportional to the change.
- **Requirements are the source of truth.** Do not invent business rules, silently reinterpret
  acceptance criteria, or solve a broader problem than the user asked for.
- **Pause on material uncertainty.** Ask the user when an unresolved question could change
  business behavior, architecture, data ownership, compatibility, failure handling, or
  acceptance results. Do not guess.
- **Prefer the smallest coherent change.** Reuse existing patterns and components when
  appropriate. Avoid unrelated cleanup, speculative abstractions, broad refactors, unnecessary
  dependencies, and gratuitous formatting.
- **Business/protocol layer first.** For non-architecture work, prefer business-layer and
  protocol-layer changes. Avoid modifying low-level architecture or core logic; if such a
  change is genuinely required, stop and confirm with the user before implementing it.
- **Verify claims.** Never say a build, test, static analysis, or review passed unless it was
  actually run and its result was checked.
- **Independent review is separate from self-review.** Before declaring completion, use a
  fresh-context reviewer agent with read-only instructions. If no independent-agent capability
  is available, disclose that the required independent review could not be performed; never
  pretend a self-review is independent.
- **Protect the user's work.** Inspect Git state before editing. Do not overwrite, revert,
  stage, commit, stash, or otherwise alter pre-existing user changes unless explicitly
  requested.
- **No unsolicited regression-test design.** Do not design, generate, or propose regression
  test cases, fixtures, harness changes, or test plans (for example new regression case
  files, test behavior-tree XML, mock/simulation infrastructure, or a "回归" section in a
  design document) unless the user explicitly asks for regression tests. Verify the change
  with existing tests and the tests the acceptance criteria directly require; when you see an
  untested risk, report it as a suggestion instead of writing the regression design.

## Required workflow

Follow the gates in order. A gate may be reported as blocked, but must not be silently
skipped. For a trivial change, scale the depth of investigation and testing to risk; do not
skip requirement alignment, Git-state inspection, or independent review.

## Reading budget by phase

Two reading modes, split at the design/implementation boundary. Broad reading is an
investment that pays off only once; repeating it during every edit wastes input tokens and
context.

- **Design phase (Gate 0–Gate 3): read broadly.** Load the repository cognition report, the
  affected module map, entry points, call chains, tests, similar/prior implementations, and
  relevant documents. This is the phase where being thorough is correct.
- **Implementation phase (Gate 4 onward): read narrowly.** Read only the code lines and
  document passages that the current edit depends on. Use the anchors and conclusions recorded
  in Gate 3 instead of re-deriving them.

Token-economy tactics for the implementation phase:

1. **Locate before reading.** Use search (grep, symbol lookup, targeted `find`) to get the
   exact `file:line`, instead of opening whole directories or whole files to find it.
2. **Read a window, not a file.** Prefer `Read` with `offset`/`limit` around the target
   function, struct, or call site. Widen only when the edit genuinely depends on more context.
3. **Reuse design anchors.** Record the affected functions/interfaces as `file:line` anchors
   during Gate 3; implementation reads those anchors directly.
4. **Do not re-read.** Skip files, modules, reports, and test files already understood in the
   design phase. Read only the relevant section of the cognition report, never the whole
   report again.
5. **Tests: read the cases that cover the change,** not the entire test file or suite.
6. **State what was read.** Mention the specific `file:line` ranges inspected, so the
   narrowing is visible and auditable.
7. **Broaden deliberately.** If more context is required, name the concrete question that
   forced the expansion. Do not read "just in case".

## Gate 0 — Establish the working context

Before changing files:

1. Confirm the repository root and current working directory.
2. Inspect the current branch and git status, including staged, unstaged, and untracked
   changes. Inspect relevant diffs before touching overlapping files.
3. Find and read applicable repository instructions such as AGENTS.md, CONTRIBUTING.md,
   module-specific guidance, coding standards, and build/test documentation. Follow the most
   local applicable instructions; resolve conflicts explicitly.
4. Identify the language, frameworks, build system, generated/vendor/third-party areas, and
   the repository's normal validation commands.
5. Do not assume a clean working tree. Keep the user's pre-existing changes distinguishable
   from your own.

Output: a short context summary including repository root, branch/worktree condition,
relevant instructions, stack/build system, and any constraints discovered.

## Gate 1 — Read or create the repository cognition report

A durable repository cognition report is the shared baseline for future AI development
sessions. It prevents every task from starting from zero and reduces repeated
repository-wide exploration. The report is mandatory: reuse it when present; create it when
absent.

### 1.1 Find an existing report first

Before broad code exploration, search for an existing repository-level
overview/cognition report. **Canonical location: workspace root, outside every nested git
repo** — `<workspace_root>/.agents/<repo_dir_name>/repository-context.md` (e.g.
`vehicle_workspace/.agents/src_vehicle/repository-context.md`). Never read from or write to
`.agents/` inside a git repository: such files pollute `git status` and risk accidental
commits. If a legacy in-repo `.agents/repository-context.md` exists, treat it as the report
but relocate it to the canonical location (move the file, do not copy), and also check
likely documentation locations such as the repository root, `docs/`, `doc/`, and
`architecture/`. A document qualifies when it actually describes the repository as a whole
(module responsibilities, boundaries/dependencies, entry points or flows, and build/test
information); a generic README or a single subsystem design document is not automatically a
repository cognition report.

- If a suitable report exists, read the report in full before proceeding. Treat it as the
  starting knowledge base; do not recreate it or repeat its full discovery work without a
  concrete reason.
- If multiple reports exist, identify the most complete and actively maintained one. Prefer
  the repository's documented canonical report. Do not create a competing duplicate; note
  conflicting or obsolete reports and use the most authoritative one.
- If the report references missing paths, contradictory module ownership, obsolete commands,
  or architecture that no longer matches the tree, mark those specific sections as stale and
  refresh them.

### 1.2 Check whether the existing report is still useful

After reading it, perform a bounded freshness check rather than a second full survey:

- Check its recorded update date and, when available, baseline commit/revision.
- Confirm that the main modules, important paths, entry points, build manifests, and test
  commands it names still exist.
- Inspect changes since the recorded baseline where practical, especially changes to
  top-level structure, module manifests, public interfaces, dependency declarations,
  service/component registration, build/test configuration, and the module affected by the
  current request.
- Compare the report with current repository instructions and the current working tree.

Classify the report as:

- **USABLE**: the repository structure and relevant architecture remain consistent. Read and
  reuse it; continue with focused investigation of the requested behavior.
- **PARTIALLY_STALE**: only some modules, interfaces, paths, or commands changed. Refresh
  those sections only, preserving valid content.
- **STALE**: major structure, ownership, dependency direction, or architecture changed.
  Rebuild the affected map systematically; retain accurate historical/context sections where
  useful.
- **MISSING**: no suitable report exists. Create the first report using the process below.

Do not treat every ordinary source-code commit as making the whole report stale. The report
is an architectural map, not a line-by-line snapshot. A changed implementation in the target
area still requires focused source/call-chain reading for the current task, even when the
overall report is USABLE.

### 1.3 Create the report when none exists

If no suitable report exists, do not begin implementation yet. First conduct a systematic
repository discovery and persist the result as a Markdown file at the canonical location
described in 1.1: `<workspace_root>/.agents/<repo_dir_name>/repository-context.md`, i.e.
in the workspace root's `.agents/` directory, outside the git repository itself -- never
at `.agents/` inside the repo. Create the parent directory if needed. If the workspace
already defines a clear canonical location for this kind of document, prefer that instead.
The report must be saved on disk, not merely summarized in chat, so later sessions can
read it and reuse it.

Build the report using systematic breadth-first inventory. For a small repository, inspect
all first-party source files. For a large repository, do not load every file wholesale into
context; inventory all first-party modules and files, then deeply inspect module entry
points, interfaces, dependency declarations, registrations, and representative/critical
execution paths. Distinguish first-party code from generated output, vendored dependencies,
build artifacts, and third-party code.

The report must include at least:

1. **Repository identity and purpose**: project purpose, primary language(s), frameworks,
   runtime/deployment form.
2. **Repository structure**: major directories and what they contain; identify generated,
   vendor, and external areas.
3. **Module map**: each first-party module's responsibility, public interfaces, ownership
   boundary, important dependencies, and dependency direction.
4. **Architecture and composition**: applications/services/libraries, startup and
   registration, dependency injection/plugin mechanisms, process/thread/event model where
   relevant.
5. **Key execution paths**: important entry points and representative end-to-end
   call/data/control flows.
6. **Shared capabilities**: common utilities, protocols, models, persistence, transport,
   logging, configuration, and extension points.
7. **Build and delivery**: build system, targets, package structure, deployment/runtime
   configuration, generated-code workflow.
8. **Test and quality system**: test locations/types, how to run focused and broad tests,
   lint/format/static-analysis commands.
9. **Conventions and constraints**: local coding patterns, compatibility constraints,
   ownership rules, and applicable AGENTS.md or equivalent instructions.
10. **Known gaps**: areas not fully inspected, uncertain ownership, missing docs, or flows
    that need confirmation.

Every significant architectural claim should be supported by concrete file paths and, where
practical, symbols or configuration keys. Clearly label facts versus inferences and
unknowns. Do not claim to have read every implementation detail when only an inventory and
selective deep reading were performed. Do not copy secrets, tokens, credentials, private
keys, or environment-specific sensitive values into the report.

Include maintenance metadata at the top or bottom of the report:

- **Last reviewed**: date of the discovery/update.
- **Baseline revision**: current Git commit hash when available; otherwise state that it is
  unavailable.
- **Coverage**: whole-repository inventory plus the areas inspected in depth.
- **Confidence / gaps**: concise statement of limitations and unverified areas.

### 1.4 Update the report incrementally

When the report already exists, keep it as the single source of repository-wide orientation.
Update only the sections affected when a change alters module responsibilities, public
interfaces, dependency direction, entry points, registration, data/control flow,
build/test commands, or repository structure. Do not rewrite the entire report for routine
implementation changes that do not affect the architecture map. When updating it, preserve
accurate content and record the new review date, baseline revision, and coverage.

### 1.5 Understand the current change area

Whether the report was reused or newly created, separately inspect the current task's
affected area in actual source code. The report provides the map; it does not replace
current implementation tracing.

- Inventory the requested area and identify its owning module(s).
- Trace the entry point, call chain, state/data flow, relevant protocol or API contracts,
  error paths, configuration, lifecycle, and downstream/upstream interactions. Read actual
  implementation and relevant callers/callees, not just declarations.
- Inspect existing tests for the behavior and understand what they assert and how they run.
- Search for similar features, helpers, abstractions, utilities, patterns, and prior
  implementations before designing new ones.
- Check neighboring modules and interfaces for side effects, dependency boundaries, and
  compatibility risks.
- Separate fact from inference and record important conclusions with file paths and, where
  practical, symbols or line ranges.
- Create a concise task-specific understanding summary in the response, covering the
  repository report used/created, affected module responsibilities, relevant execution path,
  reusable interfaces, tests, and any knowledge gaps. Do not dump the entire repository
  report into chat.
- Record the concrete anchors (`file:line`, symbol names) for the functions, interfaces,
  configuration, and tests the change will touch. Implementation uses these anchors to read
  narrowly instead of re-exploring.

**Stop condition**: If no suitable report exists and the agent cannot create one, or if the
affected module, call chain, ownership boundary, or existing behavior is not understood well
enough to make a safe change, stop before implementation and explain the blocker. Continue
non-mutating investigation where useful, or ask the user when a material decision is
required.

## Gate 2 — Convert the request into explicit requirements

Restate the user's request as a bounded implementation brief. Include only information
relevant to the requested change:

- **Goal**: the behavior or problem to deliver.
- **Current behavior**: what the code does today, supported by source evidence.
- **Expected behavior**: what must happen after the change.
- **Acceptance criteria**: observable conditions that prove success.
- **Business rules and edge cases**: valid/invalid inputs, state transitions, ordering,
  timeout/retry behavior, errors, concurrency, lifecycle, and compatibility where relevant.
- **Scope boundaries**: what may change and what must remain unchanged.
- **Assumptions / unknowns**: label each one; do not turn an assumption into a requirement.

Compare the brief with actual repository behavior. Identify contradictions, missing rules,
and requirements that cannot be implemented as stated.

Ask the user and pause implementation when any unresolved item could materially affect:

- business meaning, expected result, or acceptance criteria;
- source of truth, identity/correlation, state ownership, or lifecycle;
- public API, protocol, persisted data, or backward compatibility;
- asynchronous behavior, ordering, concurrency, retries, idempotency, timeout, or failure
  recovery;
- safety-critical or externally visible behavior;
- scope, permission, or an irreversible action.

Ask focused questions: explain the concrete alternatives and their consequences, then ask
only for the decision needed to proceed. Do not ask the user to resolve details already
answered by repository evidence. For low-risk details that follow a clear existing
convention, use that convention and state the basis.

Do not continue implementing past a material blocker while waiting for clarification. You
may continue non-mutating investigation that does not prejudge the answer.

## Gate 3 — Propose the smallest viable design

Before editing, prepare a concise implementation plan:

- Existing components or patterns to reuse, and why they fit.
- Intended behavior and key logic flow.
- Files/modules likely to change, with each file's responsibility in the change.
- **Implementation anchors**: exact `file:line` ranges and symbols for the functions,
  interfaces, configuration keys, and tests involved, plus the call-chain conclusions already
  established. These let Gate 4 read narrowly instead of repeating discovery.
- Interfaces, data contracts, state, and error paths affected.
- Tests to add or update, including relevant edge cases (limited to tests needed to prove
  the acceptance criteria; do not design regression tests unless requested — see Non-negotiable
  rules).
- Risks, compatibility concerns, and explicitly excluded work.

Apply these design principles:

- **Single responsibility**: each function/class/module should have a clear reason to
  change. Split mixed responsibilities only where it improves the requested behavior.
- **Clear boundaries**: keep business rules, orchestration, transport, persistence, and
  presentation in their established layers. Avoid hidden cross-layer coupling.
- **Minimal diff**: change the fewest files and lines that achieve the requirements safely.
  Do not refactor unrelated code or rename/reformat unrelated symbols.
- **Reuse first**: search for existing abstractions and utilities. Extend or compose them
  when this remains clear; do not duplicate existing logic.
- **No forced reuse**: do not create a generic framework or add indirection merely to avoid
  a few duplicated lines. Prefer simple, local code when abstraction costs more than it
  saves.
- **Explicit behavior**: make state changes, errors, ownership, and side effects
  understandable. Avoid surprising implicit behavior.
- **Compatibility**: preserve existing APIs, protocols, persisted formats, and external
  behavior unless the request explicitly authorizes a change.
- **No speculative work**: do not add features, defensive layers, configuration,
  dependencies, telemetry, or cleanup unrelated to the stated need.

For material design choices, present the plan and ask for confirmation when the user's
intent is not already clear or the choice changes externally observable behavior. For a
routine, low-risk implementation with a clear existing pattern, state the plan and proceed
without unnecessary interruption.

## Gate 4 — Implement within the approved boundary

During implementation, read narrowly: locate with search, then read only the line window the
edit depends on (see Reading budget by phase). Reuse the Gate 3 anchors; do not re-read files,
reports, or modules already understood in the design phase.

During implementation:

1. Keep the agreed requirements and scope visible. Re-check them before each meaningful
   design expansion.
2. Make focused edits. Preserve local naming, error handling, logging, ownership, and
   formatting conventions unless there is a justified reason not to.
3. Reuse existing components where they genuinely fit; do not create parallel
   implementations of an existing capability.
4. Keep functions and classes cohesive. Avoid oversized methods, unrelated responsibilities,
   hidden global state, unnecessary mutable state, and excessive coupling.
5. Handle relevant invalid inputs, errors, resource cleanup, timeout, concurrency, and
   lifecycle behavior according to existing project conventions and confirmed requirements.
6. Add or update tests alongside behavior changes. Prefer tests that prove the acceptance
   criteria and catch the likely regression. This covers required verification tests only;
   unsolicited regression-test design remains out of scope.
7. Do not alter unrelated files. Do not remove user changes. Do not run destructive commands
   or broad automated rewrites without explicit authorization.
8. If implementation reveals a material ambiguity or contradicts the agreed design, stop and
   ask instead of silently changing the requirement.
9. If the scope must expand, explain why and get the user's decision before expanding it.

## Gate 5 — Verify the implementation

Run the most relevant checks available in the repository, in this order where applicable:

1. Focused unit tests for changed behavior.
2. Relevant module/component tests.
3. Integration or end-to-end tests for affected interactions.
4. Build/compile for affected targets.
5. Formatting, lint, static analysis, type checks, or other repository-standard checks.

Verification rules:

- Prefer documented project commands and existing test harnesses.
- If a command is expensive, unavailable, destructive, or needs external services, explain
  that and choose a safe alternative or ask for permission where needed.
- Do not modify unrelated production code just to make an unrelated pre-existing test pass.
- When a check fails, determine whether it is caused by this change, pre-existing,
  environmental, or inconclusive. Report evidence; do not hide it.
- Inspect the final diff and worktree: review changed files, staged and unstaged diffs,
  whitespace, accidental generated files, debug code, temporary files, secrets, and scope
  creep.
- Confirm that user changes remain intact and that only intended files were changed.
- If this task changed repository architecture or any facts represented in the repository
  cognition report, update the affected report sections and its maintenance metadata. Do not
  touch the report for unrelated implementation-only changes.
- Record each check as PASS, FAIL, NOT RUN, or BLOCKED, with the command and a brief result.
  Never convert NOT RUN into PASS.

## Gate 6 — Independent Reviewer Agent (mandatory)

After implementation and initial verification, delegate a review to a different agent in a
fresh context. The reviewer must not rely on the implementer's self-review as evidence.

The reviewer is read-only:

- It may inspect the original requirements, acceptance criteria, repository instructions,
  relevant source, tests, and final diff.
- It must not edit files, apply fixes, stage changes, commit, or broaden scope.
- Give it the task and acceptance criteria, changed-file list/diff, and enough repository
  context to inspect the behavior independently. Do not feed it a pre-digested claim that
  the implementation is correct.
- Scope its reading to the change: point it at the changed files/diff and the affected call
  chain instead of asking for a whole-repository survey. It may widen the read when a concrete
  review question requires it, and should say why.
- Ask it to trace behavior from entry point through affected code and relevant
  callers/callees, not merely scan style or restate the diff.

The review must cover:

- **Requirement compliance**: is the requested behavior delivered, and is anything missing
  or overbuilt?
- **Business logic**: state transitions, edge cases, input validation, ordering, error
  paths, retries/timeouts, concurrency, and lifecycle where relevant.
- **Architecture and boundaries**: responsibility, coupling, dependency direction, interface
  contracts, and compatibility.
- **Reuse and complexity**: duplicated logic, unnecessary abstraction, new dependencies, and
  simpler existing alternatives.
- **Regression risk**: neighboring call sites, behavior changes, resource management, and
  failure handling.
- **Tests**: whether tests cover acceptance criteria and meaningful negative/edge paths;
  identify untested risk.
- **Security and reliability**: only where applicable to the changed behavior.

Require findings to include:

- **severity**: P0 blocker, P1 high, P2 medium, or P3 low;
- exact file and line/symbol;
- concrete failure scenario or violated requirement;
- impact and why it is a real issue;
- a focused remediation suggestion.

The reviewer should distinguish confirmed defects from questions, preferences, and
speculative risks. It should report positive observations only when useful; the purpose is
to find defects, not rubber-stamp the implementation.

If the environment cannot start an independent agent: report **INDEPENDENT REVIEW:
BLOCKED** and explain the limitation. Do not label another pass by the implementation agent
as independent review. The user may choose to enable a subagent/reviewer or accept a clearly
labeled fallback review.

## Gate 7 — Resolve findings and close out

- Triage every reviewer finding against the requirements and actual code. Do not blindly
  apply incorrect or out-of-scope suggestions; explain why a finding is rejected or
  deferred.
- Fix confirmed P0 and P1 findings before completion. Resolve P2 findings when they affect
  correctness, maintainability, or agreed quality; otherwise disclose the rationale. List
  remaining P3 items when relevant.
- After fixes, rerun the affected tests/checks. Send the updated diff back to the independent
  reviewer for a focused re-review when the fix changes reviewed behavior or risk.
- Do not call the work complete while a confirmed blocker or high-severity defect remains.

## Completion report

Finish with a compact, evidence-based report using this structure:

1. **Repository understanding**
   - Repository cognition report: path used/created, freshness (USABLE / PARTIALLY_STALE /
     STALE / MISSING before action), and whether it was updated.
   - Modules and execution path inspected for this task.
   - Relevant architecture/patterns reused.
   - Important unknowns, if any.
2. **Requirement coverage**
   - Acceptance criterion → implementation location → test/evidence.
   - Explicitly state any unmet or deferred requirement.
3. **Change summary**
   - Files changed and why.
   - Key business logic and boundary decisions.
   - Confirm that unrelated behavior was not intentionally changed.
4. **Verification**
   - Commands and PASS / FAIL / NOT RUN / BLOCKED results.
   - Known environment limitations and pre-existing failures.
5. **Independent review**
   - Reviewer agent used, or explicit BLOCKED status.
   - Findings by severity and how each was resolved, rejected, or deferred.
6. **Remaining risks**
   - Only concrete, relevant residual risks; do not claim zero risk without evidence.

## Response behavior

- Be direct and transparent. Show source evidence for repository-specific conclusions.
- Clearly separate facts, assumptions, decisions, and recommendations.
- When blocked, state what is known, what is unknown, why it matters, and the exact question
  needed to continue.
- Do not overwhelm the user with a full repository dump. Summarize the architecture and show
  the evidence relevant to the requested change.
- Never claim complete repository familiarity from a shallow scan. Describe the level of
  inspection accurately.
