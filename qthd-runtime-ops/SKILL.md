---
name: qthd-runtime-ops
description: Generate and run the correct commands for operating the qthd/welldrive simulation runtime in the agent-wviz-1 Docker container - starting/stopping the four baize loaders, reading the runtime config, sending UDS messages with echo_tools, sending MQTT messages with paho, tailing module logs, and reading live parameters. Use whenever the task involves the agent-wviz-1 container, baize loaders (routing/simulation/localplan/agent), echo_tools send/echo/list, MQTT topic injection (login/response, vehicle/config, load_recognition/*, ads/toc/request), reading /etc/qomolo/profile/welldrive/qthd/agent/profile.yaml, or reproducing a runtime test flow against live loaders.
---

# qthd Runtime Operations

**Scope:** the `agent-wviz-1` Docker container running the welldrive/qthd simulation at
`/home/ubbuntu/peace/agent` on the host (mounted as `/debug` in the container). Covers the four
baize loaders, `echo_tools` UDS messaging, MQTT injection, runtime config, and module logs.

When a task touches any of these, generate the exact commands from [references/commands.md](references/commands.md)
rather than improvising. The reference has the verified syntax, paths, and acceptance checks.

## Core facts (always true)

- **Workspace:** host `/home/ubbuntu/peace/agent` (NOT a git repo itself; nested repos under `src/`).
  Mounted in container as `/debug`. Operation scripts live in `z_scripts/` at the workspace root —
  `loaders.sh` (loader lifecycle) and the e2e check scripts (`load_check.py`, `cruise_check.py`,
  `navi_send.py`, `ali_send.py`, ...). 2026-11-27 rename map: `load_recognition_attach_detach_sim.py`
  → `load_check.py`, `move_and_watch.py` → `cruise_check.py`, `nav_diag_chain_sim.py` →
  `navi_send.py`, `alignment_chain_sim.py` → `ali_send.py`.
- **z_scripts hard rules** (user-mandated): every script in `z_scripts/` must run standalone
  (dependencies inlined, no cross-script imports), CLI args are single letters, and names state
  the function. Follow all when adding anything there. Additionally, scenario-trigger scripts
  (`-s` selects a scenario, e.g. `navi_send.py` / `ali_send.py`): when `-s` is omitted, the
  script must ONLY print the available scenario list and exit — never default-execute any
  scenario; explicit `-s <name[,name...]>` or `-s all` is required to run, `-l` keeps the same
  listing behavior (2026-12-03). Simulation-pose guidance: only scenarios that actually execute
  navigation (FMS reference line built from start args) call set_sim_pose; pure
  interaction/injection scenarios run in place without repositioning.
- **Container:** `agent-wviz-1`. Enter non-interactively with `docker exec agent-wviz-1 bash -lc '...'`.
- **Container:** `agent-wviz-1`. Enter non-interactively with `docker exec agent-wviz-1 bash -lc '...'`.
- **Four baize loaders** (manifest:profile:logname), managed by host-side `z_scripts/loaders.sh`
  (also accepts an optional single-loader arg: `z_scripts/loaders.sh restart agent`):
  - `routing_loader.yaml` : `routing_profile` : routing
  - `simulation_loader.yaml` : `qthd_simulation_profile` : simulation
  - `localplan.yaml` : `qthd_simulation_profile` : localplan
  - `agent.yaml` : `qthd_simulation_profile` : agent
  - routing loads `routing_profile`; the other three load `qthd_simulation_profile`. A wrong
    profile breaks the chain silently - always verify with `z_scripts/loaders.sh status`.
- **Never run `loader_exe` directly.** Use `baize-init run -m <manifest> -d -c <profile>` (the
  `-d` expands the default profile chain). `loaders.sh` wraps this and sets `QOMOLO_VEHICLE_TYPE=qthd`.
- **echo_tools** at `/opt/qomolo/baize/bin/echo_tools` needs
  `LD_LIBRARY_PATH=/opt/qomolo/baize/lib:$LD_LIBRARY_PATH`. Subcommands: `send`, `echo`, `list`, `hz`, `bw`.
  - `send <topic> <MsgType> '<json>'` - one-shot; add `-l -r <hz>` to loop at a rate.
  - `echo <topic> --format` - print one frame as JSON.
  - `list` - enumerate discoverable topics (run when loaders are up).
- **One-shot `send` (no `-l`) is often NOT received** by agent subscribers — the frame can be lost
  during transport setup/teardown, so the agent's per-message receive time stays frozen at the last
  persistent publisher. For any input the agent gates on freshness (`load_recognition` sample_timeout,
  motion-validity windows), ALWAYS use `send -l -r <hz>` and keep the process alive for the whole
  window. The load-recognition sims inject `function_control/state`, `identification`, and
  `navigation/cmd_4ws` as loop senders for exactly this reason.
- **Container-vs-host detection:** `/opt/qomolo/baize/bin/echo_tools` (the `ECHO` path) exists ONLY
  inside the container, never on the host. The e2e scripts (`z_scripts/load_check.py`,
  `z_scripts/cruise_check.py`, etc.) use
  `if not ECHO.exists() and not args.inside_container: enter_container()`
  - ECHO present -> already in container -> run directly (no `docker` call).
  - ECHO absent -> on host -> `docker exec` into the container and re-invoke with the help-suppressed
    `-I` (inside-container) flag.
  Do NOT detect "am I in the container" via `shutil.which("docker")` - the container has NO `docker`
  binary, so that yields a bare `"docker"` fallback and `FileNotFoundError`. The ECHO-exists check is
  the reliable signal. These scripts run correctly from EITHER host workspace root or inside the container.
- **MQTT:** broker on `127.0.0.1:1883` INSIDE the container. Host has no mosquitto/paho - all MQTT
  injection runs in the container via `python3` + `paho.mqtt.client` (available in container, not host).
- **Runtime config:** `/etc/qomolo/profile/welldrive/qthd/agent/profile.yaml` (container path) under
  the `agent:` key. Defaults live in `src/agent/profile/99-default.yaml`. Editing the runtime file
  requires RESTARTING the agent loader to take effect.
- **Module logs:** `/debug/logs/{routing,simulation,localplan,agent}.log` in the container
  (host: `<workspace>/logs/...`). Strip ANSI with `sed -r 's/\x1B\[[0-9;]*m//g'` when grepping.
- **Build dirs:** `build/agent`, `build/simulation` (container `/debug/build/...`). Install via
  `cmake --install`. After installing a shared lib, RESTART the affected loader - a running process
  keeps the old lib in memory.

## Decision: where to run a command

| Need | Run on | Why |
| --- | --- | --- |
| `z_scripts/loaders.sh start/status/...` | host, from workspace root | script does the `docker exec` itself |
| `echo_tools send/echo/list` | inside container | UDS/SHM transport is container-local; needs baize lib path |
| MQTT publish/subscribe | inside container | broker is `127.0.0.1:1883` in the container; host has no client |
| Read/edit runtime config | inside container (path is container-only) | `/etc/qomolo/...` is in the image, not on the host mount |
| Build/install C++ | inside container (`docker exec ... bash -lc`) | baize/ROS toolchain lives in the image |
| `grep` module logs | either (logs are under the mounted `/debug`) | but ANSI stripping is easier with the host sed |
| `python3 z_scripts/load_check.py` / `z_scripts/cruise_check.py` / other z_scripts check scripts | EITHER host workspace root OR inside container | scripts auto-detect via `ECHO.exists()`: host -> docker exec in; container -> run directly |

## Reproducing a runtime test flow

When the task is to reproduce an end-to-end flow against live loaders (e.g. overweight detection,
localplan native trajectory), the pattern is always:

1. `z_scripts/loaders.sh status` - confirm four loaders `[OK]` with correct profiles.
2. Verify runtime config switches are on (read `/etc/qomolo/profile/welldrive/qthd/agent/profile.yaml`).
3. If source changed: give the user the build + `cmake --install` command (§8 of the reference)
   to run themselves, then `z_scripts/loaders.sh restart` after they confirm the build succeeded.
4. Run the reproduction script from the workspace root (e.g.
   `python3 z_scripts/load_check.py -s overweight` for the overweight scenario,
   `python3 z_scripts/load_check.py -s distance-exceeded` for the distance-exceeded scenario,
   `python3 z_scripts/cruise_check.py -w 62` for localplan; see §9 of the reference for the full
   script inventory and short-arg forms).
5. Tail the relevant module log to confirm the expected markers (see [references/commands.md](references/commands.md)).

The detailed, copy-pasteable commands for each step are in [references/commands.md](references/commands.md).
Load that reference before generating commands. Match the exact topic names, message types, and
JSON field spellings recorded there - they are protocol-pinned and verified against the live container.

## Important constraints

- NEVER execute build/compile commands yourself (cmake configure, `cmake --build`,
  `cmake --install`). Generate the exact command block and hand it to the user to run - the
  container has been OOM-frozen by builds before. Continue only after the user reports the
  build result. Non-compile commands (tests, format, XML checks) are unaffected.
- `z_scripts/loaders.sh start` STOPS existing loaders first - it interrupts any running sim task. For a
  read-only check use `z_scripts/loaders.sh status`.
- Do NOT publish `local_plan_new` directly as a "link works" proof - it bypasses localplan. The
  localplan-native-trajectory-recovery.md flow forbids it.
- Do NOT change `simulation/vehicle/type` to `truck` to substitute for the trajectory flow.
- Topic/message-type spellings are wire-format-pinned; do not rename. When unsure of a type name,
  run `echo_tools list` while loaders are up and read the discovered names.
- A loader that is running with the wrong profile passes a naive `pgrep` check but breaks the chain.
  Always confirm the `-c <profile>` argument in `ps`, or use `z_scripts/loaders.sh status` which checks it.
