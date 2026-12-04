# qthd Runtime Operations - Command Reference

Commands verified against the live `agent-wviz-1` container on 2026-08-29; loader lifecycle,
script locations, and short-arg forms re-verified on 2026-11-27 (scripts moved from workspace
root to `z_scripts/` and renamed). Paths, topic names, message types, and JSON field spellings
are protocol-pinned - copy them verbatim.

## 1. Docker: start / enter / inspect

```bash
# Is the container running?
docker ps --filter name=agent-wviz-1 --format '{{.Names}} {{.Status}}'

# Run a one-shot command inside (non-interactive). Always use bash -lc so the login
# profile sets up PATH/LD_LIBRARY_PATH.
docker exec agent-wviz-1 bash -lc '<command>'

# Get an interactive shell
docker exec -it agent-wviz-1 bash -lc 'bash'

# Container mounts: host /home/ubbuntu/peace/agent  ->  container /debug
docker exec agent-wviz-1 bash -lc 'ls /debug/src/agent | head'
```

Host workspace is `/home/ubbuntu/peace/agent`. It is NOT itself a git repo - run git against the
nested repo, e.g. `git -C src/agent status --short` (from the workspace root on the host).

## 2. Loaders: start / stop / restart / status

The host-side wrapper `z_scripts/loaders.sh` manages all four baize loaders. **Run from the
workspace root** (it does the `docker exec` itself). It also takes an optional loader name to
act on a single loader instead of all four.

```bash
cd /home/ubbuntu/peace/agent

./z_scripts/loaders.sh start      # stop old, start all four, wait for ready, print profile check
./z_scripts/loaders.sh status     # read-only: show running loaders + profile verification (USE THIS for checks)
./z_scripts/loaders.sh restart    # equivalent to start (stop then start)
./z_scripts/loaders.sh stop       # stop all four

./z_scripts/loaders.sh restart agent   # act on a single loader only (routing/simulation/localplan/agent)
```

> Always pass an explicit subcommand — invoking `./z_scripts/loaders.sh` with no arguments
> currently aborts with `$1: unbound variable` (`set -u`) instead of defaulting to status.

What `start` does: stops existing loaders (`pkill -f 'loader_exe -m /debug/startup/'`), then for
each entry runs inside the container:

```bash
export QOMOLO_VEHICLE_TYPE=qthd
exec /opt/qomolo/middleware-abstraction/utility/baize_utils/scripts/baize-init run \
  -m /debug/startup/<manifest>.yaml -d \
  -c /debug/startup/<profile>  > /debug/logs/<name>.log 2>&1
```

Manifest → profile mapping (the source of truth - a wrong profile silently breaks the chain):

| Loader   | Manifest                  | Profile                    | Log            |
| -------- | ------------------------- | -------------------------- | -------------- |
| routing  | `/debug/startup/routing_loader.yaml` | `/debug/startup/routing_profile` | `routing.log` |
| simulation | `/debug/startup/simulation_loader.yaml` | `/debug/startup/qthd_simulation_profile` | `simulation.log` |
| localplan | `/debug/startup/localplan.yaml` | `/debug/startup/qthd_simulation_profile` | `localplan.log` |
| agent    | `/debug/startup/agent.yaml` | `/debug/startup/qthd_simulation_profile` | `agent.log` |

### Manual single-loader start (when not using loaders.sh)

In separate container terminals (keep each in foreground), or via `docker exec -d`:

```bash
docker exec -d agent-wviz-1 bash -lc \
  'export QOMOLO_VEHICLE_TYPE=qthd; exec /opt/qomolo/middleware-abstraction/utility/baize_utils/scripts/baize-init run -m /debug/startup/agent.yaml -d -c /debug/startup/qthd_simulation_profile > /debug/logs/agent.log 2>&1'
```

### Verify loaders are actually running with the right profile

```bash
cd /home/ubbuntu/peace/agent
./z_scripts/loaders.sh status
```

Or raw process check (confirm the `-c <profile>` argument is present):

```bash
docker exec agent-wviz-1 bash -lc \
  "ps -eo pid,etimes,args | grep 'loader_exe -m /debug/startup/' | grep -v grep"
```

Acceptance: four `loader_exe` lines; routing has `-c /debug/startup/routing_profile`; the other
three have `-c /debug/startup/qthd_simulation_profile`. No duplicate manifest instances.

## 3. Reading the runtime config

Runtime config (container-only path, NOT on the host mount):

```
/etc/qomolo/profile/welldrive/qthd/agent/profile.yaml
```

Under the `agent:` key. Defaults are in `src/agent/profile/99-default.yaml` (host workspace).

### Dump key switches

```bash
docker exec agent-wviz-1 bash -lc 'python3 -c "
import yaml
a = yaml.safe_load(open(\"/etc/qomolo/profile/welldrive/qthd/agent/profile.yaml\"))[\"agent\"]
print(\"sim=\", a.get(\"sim\"))
print(\"load_recognition_enable=\", a.get(\"load_recognition_enable\"))
lr = a.get(\"load_recognition\", {})
print(\"feature_enable=\", lr.get(\"feature_enable\"))
print(\"payload_limit_kg=\", lr.get(\"payload_limit_kg\"))
"'
```

### Read the whole agent section as JSON (greppable)

```bash
docker exec agent-wviz-1 bash -lc \
  'python3 -c "import yaml,sys,json; print(json.dumps(yaml.safe_load(open(\"/etc/qomolo/profile/welldrive/qthd/agent/profile.yaml\"))[\"agent\"], indent=2, ensure_ascii=False))"'
```

### Editing config (requires agent loader restart)

```bash
# Edit inside the container
docker exec agent-wviz-1 bash -lc 'vi /etc/qomolo/profile/welldrive/qthd/agent/profile.yaml'
# Then restart the agent loader (only agent if only agent config changed)
cd /home/ubbuntu/peace/agent
./z_scripts/loaders.sh restart
```

Editing the file does NOT change a running process - you must restart the loader.

## 4. echo_tools: UDS message send / echo / list

Binary: `/opt/qomolo/baize/bin/echo_tools`. **Always set the lib path** or it fails to load transport libs.

```bash
# Standard env inside the container
export PATH=/opt/qomolo/baize/bin:$PATH
export LD_LIBRARY_PATH=/opt/qomolo/baize/lib:$LD_LIBRARY_PATH
```

### List discoverable topics (run when loaders are up)

```bash
docker exec agent-wviz-1 bash -lc \
  'export LD_LIBRARY_PATH=/opt/qomolo/baize/lib:$LD_LIBRARY_PATH; /opt/qomolo/baize/bin/echo_tools list 2>&1 | head -60'
```

### Echo one frame from a topic (observe what's being published)

```bash
docker exec agent-wviz-1 bash -lc '
  export PATH=/opt/qomolo/baize/bin:$PATH
  export LD_LIBRARY_PATH=/opt/qomolo/baize/lib:$LD_LIBRARY_PATH
  timeout 3 echo_tools echo function_control/state --format
'
```

Common topics to echo: `localization/odom`, `function_control/state`, `identification`,
`local_plan_new`, `agent/route_request`, `agent/route_response`, `drive_task/request`,
`estimated_trailer_states`.

### Send a one-shot UDS message

```bash
docker exec agent-wviz-1 bash -lc '
  export LD_LIBRARY_PATH=/opt/qomolo/baize/lib:$LD_LIBRARY_PATH
  /opt/qomolo/baize/bin/echo_tools send <topic> <MsgType> '"'"'<json>'"'"'
'
```

Examples (verified message types):

```bash
# Stop the simulation trajectory vehicle (SimulationCommand action=2 = kStop).
# After kStop, sim no longer publishes localization/odom, function_control/state,
# identification, control_cmd - so injected messages have no competition.
/opt/qomolo/baize/bin/echo_tools send /simulation/command SimulationCommand \
  '{"action":2,"scenario":"load-recognition","new_vehicle_state":{"pose":{"position":{"x":0.0,"y":0.0,"z":0.0},"orientation":{"x":0.0,"y":0.0,"z":0.0,"w":1.0}},"linear_velocity_mps":{"x":0.0,"y":0.0,"z":0.0},"linear_acceleration_mpss":{"x":0.0,"y":0.0,"z":0.0},"angular_velocity_ps":{"x":0.0,"y":0.0,"z":0.0}}}'

# Inject function state with a load value (loop at 40 Hz)
/opt/qomolo/baize/bin/echo_tools send -l -r 40 function_control/state FunctionState \
  '{"chassis_status":{"truck_load_kg":11000,"chassis_ready":true},"coupling":{"trailer_types":["semitrailer"],"vehicle_allow_move_sts":1}}'

# Inject longitudinal acceleration (for straight-line start motion validity)
/opt/qomolo/baize/bin/echo_tools send -l -r 30 identification IdentificationResults \
  '{"lon_acc_mpss":{"value":0.2,"valid":true}}'

# Chassis motion placeholder (needed by some BT nodes)
/opt/qomolo/baize/bin/echo_tools send -l -r 30 navigation/cmd_4ws ChassisMotion '{}'
```

### Send flags

- `-l, --loop` : repeat forever (terminate the process to stop).
- `-r, --rate INT` : publish rate in Hz (use with `-l`).
- Without `-l` : one-shot, exits after sending.

> **One-shot vs loop caveat:** a one-shot `send` (no `-l`) to a topic the agent subscribes to is
> often NOT received — the message can be lost during the publisher's transport setup/teardown. The
> agent's per-message "receive time" (e.g. `func_state_receive_time_ns`) then stays frozen at the
> last persistent publisher's frame. For any input the agent gates on freshness
> (`load_recognition` sample/`sample_timeout`, motion-validity windows), ALWAYS use `send -l -r <hz>`
> and leave the process running for the whole window. The overweight/distance-exceeded sims rely on
> this: `function_control/state`, `identification`, `navigation/cmd_4ws` are all loop senders.

## 5. MQTT: publish / subscribe (inside container only)

Broker: `127.0.0.1:1883` **inside the container**. The host has NO mosquitto clients and NO paho -
run all MQTT from inside the container. `paho.mqtt.client` is installed in the container's python3.

### Publish one message

```bash
docker exec agent-wviz-1 bash -lc 'python3 -c "
import paho.mqtt.client as mqtt, json, time
c = mqtt.Client(); c.connect(\"127.0.0.1\", 1883, 60); c.loop_start()
c.publish(\"<topic>\", json.dumps(<payload>, separators=(\",\",\":\")), qos=0).wait_for_publish(5)
c.loop_stop(); c.disconnect()
"'
```

### Subscribe and print (observe a topic)

```bash
docker exec agent-wviz-1 bash -lc 'python3 -c "
import paho.mqtt.client as mqtt
def on_msg(c,u,m): print(m.topic, \"=\", m.payload.decode(errors=\"replace\"))
c = mqtt.Client(); c.on_message = on_msg
c.connect(\"127.0.0.1\", 1883, 60); c.subscribe(\"<topic>\", qos=0)
c.loop_forever()
"'
```

### Verified MQTT topics and payloads (welldrive/qthd)

```python
# Login success (unblocks the agent login gate). Use a fresh transId each time.
topic: "login/response"
payload: {"header":{"transId":"<unique-id>","timestamp":"<ms>"},"body":{"errorCode":"","errorMsg":""}}

# Vehicle config (carries load_limit = payload_limit_kg source)
topic: "vehicle/config"
payload: {"load_limit":10000,"straight_speed":3.0,"curve_speed":2.0,"lane_change_speed":2.0,"weather_control_mode":0}

# Load recognition runtime config
topic: "load_recognition/config"
payload: {"feature_enable":true,"tractor_curb_mass_kg":8000.0,"debounce_time":0.3,"hysteresis":100.0,
          "sample_timeout":0.5,"max_detection_distance_m":10.0,"min_speed_mps":0.2,"max_speed_mps":3.0,
          "min_longitudinal_accel_mps2":0.1,"min_accel_duration":0.2,"max_abs_yaw_rate_radps":0.05,
          "max_abs_steering_angle_rad":0.08,"max_position_step_m":1.0}

# Trailer config (attach = [{type:semitrailer}], detach = [])
topic: "vehicle/trailer/config"
payload: {"trailer":[{"type":"semitrailer"}]}     # attach
payload: {"trailer":[]}                            # detach

# Sim attach-completed trigger (gated by agent.sim)
topic: "load_recognition/simulation/attach_completed"
payload: true

# Load mass reset (agent -> vehicle; observe to confirm a detection cycle started)
topic: "load_mass_reset"
payload: true

# Localization / odometry (inject straight-line motion for start-motion validity)
topic: "localization/odom"
payload: {"pose":{"position":{"x":<m>,"y":0.0,"z":0.0}},
          "vel":{"linear":{"x":<mps>,"y":0.0,"z":0.0},"angular":{"x":0.0,"y":0.0,"z":0.0}}}

# Cruise navigation request (kicks the routing->localplan->sim chain)
topic: "ads/toc/request"
payload: {"request_type":3120,"request_id":"<unique>","goal":{"x":<-27.7666>,"y":<85.7049>}}
```

The `load_recognition/simulation/attach_completed` route must exist in `startup/agent.yaml`:
`rr_mqtt_all -> agent_loader.load_recognition/simulation/attach_completed`. Without it the MQTT
publish has no subscriber.

## 6. Reading live parameters / state

### Current truck_load_kg as seen by the agent

```bash
docker exec agent-wviz-1 bash -lc '
  export PATH=/opt/qomolo/baize/bin:$PATH
  export LD_LIBRARY_PATH=/opt/qomolo/baize/lib:$LD_LIBRARY_PATH
  timeout 3 echo_tools echo function_control/state --format
'
```
Look at `chassis_status.truck_load_kg` and `chassis_status.chassis_ready`.

### Current vehicle pose / speed

```bash
docker exec agent-wviz-1 bash -lc '
  export PATH=/opt/qomolo/baize/bin:$PATH
  export LD_LIBRARY_PATH=/opt/qomolo/baize/lib:$LD_LIBRARY_PATH
  timeout 3 echo_tools echo localization/odom --format
'
```

### Publish rate of a topic (sanity check it's alive)

```bash
docker exec agent-wviz-1 bash -lc '
  export LD_LIBRARY_PATH=/opt/qomolo/baize/lib:$LD_LIBRARY_PATH
  timeout 5 /opt/qomolo/baize/bin/echo_tools hz localization/odom
'
```

## 7. Tailing module logs

Logs: `/debug/logs/{routing,simulation,localplan,agent}.log` in the container (= host
`<workspace>/logs/...` on the mount). They contain ANSI color codes - strip when grepping.

### Live tail

```bash
docker exec agent-wviz-1 bash -lc 'tail -f /debug/logs/agent.log'
```

### Grep for specific markers (ANSI-stripped)

```bash
docker exec agent-wviz-1 bash -lc '
  sed -r "s/\x1B\[[0-9;]*m//g" /debug/logs/agent.log | grep -E "publishRouteRequest|routeResponseCallback|CheckRouteResponse|global_lane_sequence" | tail -n 30
'

# Load-recognition markers (overweight AND distance-exceeded scenarios)
docker exec agent-wviz-1 bash -lc '
  grep -E "Accepted simulated attach-completed event|Start initial load recognition cycle|Overweight confirmed|Trailer count reduced|Load recognition recovery PASS|distance exceeded|cleared on new cycle|Load recognition PASS" /debug/logs/agent.log | tail -n 20
'

# localplan markers
docker exec agent-wviz-1 bash -lc '
  grep -E "Start request|Started a new task|final trajectory size|maneuver input error" /debug/logs/localplan.log | tail -n 40
'

# routing markers
docker exec agent-wviz-1 bash -lc '
  grep -E "Candidate Source States Size|Agent route response published" /debug/logs/routing.log | tail -n 20
'
```

## 8. Build / install / unit tests (source changed)

### Build and install the agent

**Do NOT execute this yourself.** Present the block to the user; they run it. Only continue
(restart, log checks) after they report the result.

```bash
docker exec agent-wviz-1 bash -lc '
  cmake -S /debug/src/agent -B /debug/build/agent -DBUILD_UNIT_TESTS=ON &&
  cmake --build /debug/build/agent --target agent_core -j2 &&
  cmake --install /debug/build/agent
'
```

> Concurrency limit: `-j2` is deliberate, not a typo. The container has 20 cores / 31Gi but the
> four baize loaders are usually already running and occupy a chunk of RAM; C++17
> template-heavy translation units (behavior, trajectory_converter) each peak at several GB
> under g++. `-j4` reliably OOMs and freezes the container. Do not raise this without first
> confirming `free -h` shows ample headroom. If even `-j2` is tight, drop to `-j1`.

Then restart the agent loader so the new `.so` is loaded:

```bash
cd /home/ubbuntu/peace/agent
./z_scripts/loaders.sh restart
```

> Shared-lib naming gotcha: runtime lib is `libagent_agent_communication.so` (double `agent`
> prefix), symlinked `.so -> .so.0.1.<n> -> .so.0` (real file). `cmake --install` handles this;
> if copying by hand, write to the real file `.so.0`, not the intermediate symlink.

### Run unit tests (needs full LD_LIBRARY_PATH for gtest discovery)

```bash
docker exec agent-wviz-1 bash -lc '
  export LD_LIBRARY_PATH=/debug/build/agent/bin:/debug/install/lib:/opt/qomolo/baize/lib:/opt/qomolo/welldrive/lib:/opt/qomolo/welldrive/third_party/behaviortree/lib:/opt/qomolo/welldrive/third_party/lanelet2/lib:/opt/qomolo/common_q/lib:$LD_LIBRARY_PATH
  /debug/build/agent/tests/agent_behavior_test --gtest_filter="*LoadRecognition*"
'
```

### Validate behavior-tree XML (CI gate)

```bash
python3 src/agent/ci_script/check_bt_xml.py src/agent/config/bt '*.xml'
```

## 9. End-to-end reproduction scripts (z_scripts/, run from host workspace root OR inside container)

All scripts live in `z_scripts/` at the workspace root. **z_scripts hard rules (user-mandated,
2026-11-27):** every script runs standalone (dependencies inlined, no cross-script imports),
CLI args are single letters (`-x/-y/-t` start point, `-g` goal, `-s` scenario, `-T`/`-e`
timeouts, `-w` watch seconds, `-S` skip pose setup, `-C` container name, `-H` force-host,
`-I` inside-container marker), names state the function. 2026-11-27 rename map:
`load_recognition_attach_detach_sim.py`→`load_check.py`, `move_and_watch.py`→`cruise_check.py`,
`nav_diag_chain_sim.py`→`navi_send.py`, `alignment_chain_sim.py`→`ali_send.py`,
`fms_nav_test.py`→`fms_navi.py`, `straight_drive_sim.py`→`straight_drive.py`,
`switchover_ready_response_test.py`→`switchover_check.py`,
`ts_button_baize_send_test.py`→`ts_button.py`. `loaders.sh`/`set_sim_pose.sh`/
`attach_detach_trailer.sh` kept their names.

### Main check scripts

```bash
# Load-recognition state machine. -s picks the scenario; default all:
#   1/disabled, 2/motion-gating, 3/invalid-data, 4/overweight,
#   5/distance-exceeded, 6/pass-stop-restart
python3 z_scripts/load_check.py                 # all scenarios in order
python3 z_scripts/load_check.py -s overweight
python3 z_scripts/load_check.py -s distance-exceeded

# Cruise chain: routing -> localplan -> sim, watch real vehicle motion + arrival
python3 z_scripts/cruise_check.py                       # default start/goal full-chain check
python3 z_scripts/cruise_check.py -g '-20,120' -w 90    # custom goal + watch window
python3 z_scripts/cruise_check.py -a -r 1.5 -e 150      # keep watching until arrival (tol 1.5m)
python3 z_scripts/cruise_check.py -x -5.5 -y 147.5 -t -1.58 -S   # custom start, skip pose setup

# Navigation / alignment diagnostic-chain sims (trigger the diag rules by the nav rulebook)
python3 z_scripts/navi_send.py    # nav diag chain, 4 scenarios
python3 z_scripts/ali_send.py     # alignment lifecycle 1->7->8->4->2
```

Other tools in `z_scripts/`: `straight_drive.py` (straight-line motion injection), `fms_navi.py`
(FMS-side navigation), `switchover_check.py` (switchover ready/response), `ts_button.py`
(through-station button, inlines the agent-loader restart), `set_sim_pose.sh` /
`attach_detach_trailer.sh` (pose / trailer attach-detach helpers).

### Auto host/container detection (all Python scripts above)

The scripts detect their environment via `ECHO = Path("/opt/qomolo/baize/bin/echo_tools")`, a
path that exists ONLY inside the container:

```python
if not ECHO.exists() and not args.inside_container:
    return enter_container(args)   # on host: docker exec into agent-wviz-1, re-invoke with -I
# else: already in container (ECHO exists), run directly
```

- **On the host** (workspace root): `ECHO` absent -> `docker exec agent-wviz-1 python3 -u
  /debug/z_scripts/<script>.py -I ...` (the host has `docker` on PATH).
- **Inside the container**: `ECHO` present -> run directly, never calls `docker`.

Do NOT change this to `shutil.which("docker")`-based detection - the container has NO `docker`
binary, so `which` returns None and a bare `"docker"` fallback throws `FileNotFoundError`. The
`ECHO.exists()` check is the reliable container signal.

For the overweight test, see `超重检测仿真复现流程.md`; for localplan, see
`localplan-native-trajectory-recovery.md`; for the nav/alignment diag chains, see the
nav-diag-chain-sim-script and alignment-chain-sim-script memory notes.
