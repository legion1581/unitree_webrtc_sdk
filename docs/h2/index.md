# H2

API reference for Unitree **H2** (Air, EDU) on its latest firmware.

## Requirements

| | |
|---|---|
| Connection | `LocalAP`, `LocalSTA` or `Remote`; see [Getting Started](../getting-started.md#connection-methods) |
| AES key | **Required** for `LocalAP` and `LocalSTA`: the robot's AES-128 key as 32 hex chars (`aes_key=`). See [The AES key](../getting-started.md#the-aes-key). |
| Peers | More than one WebRTC client can be connected at the same time. Every client receives the topics and can call the services; their commands are not coordinated. |
| Motion mode | `ai`, the only mode. `sport` is served only while it is active (the default at boot). |
| `RobotConnection(robot=...)` | **`"H2"`** (the default is `"Go2"`). With `RobotConnection.from_env()`, set `UNITREE_ROBOT=H2` or pass `robot="H2"`. |

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="H2").connect()   # STA
# conn = RobotConnection(method="LocalAP", aes_key="<32 hex chars>", robot="H2").connect()  # robot hotspot
ChannelFactoryInitialize(conn)
```

Every client below exists as a blocking class (`LocoClient`) and an async twin with the same methods (`AsyncLocoClient`). Every client accepts `connection=` as its first argument and needs `Init()` before use. The pages document the blocking signatures.

## Services

The bridge forwards these RPC services (`rt/api/<service>/request`).

| Service | Client class | Module | Page |
|---|---|---|---|
| `sport` | `LocoClient`, `LocoStateMonitor` | `h2.loco.h2_loco_client`, `h2.loco.h2_loco_state` | [Loco](loco.md) |
| `arm` | `H2ArmActionClient` | `h2.arm.h2_arm_action_client` | [Arm](arm.md) |
| `voice` | `AudioClient` / `VuiClient` | `h2.audio.h2_audio_client` | [Audio & VUI](audio.md) |
| `gpt` | `GptClient` | `h2.gpt.gpt_client` | [GPT](gpt.md) |
| `motion_switcher` | `MotionSwitcherClient` | `comm.motion_switcher.motion_switcher_client` | [Motion Switcher](motion-switcher.md) |
| `robot_state` | `RobotStateClient` | `h2.robot_state.robot_state_client` | [Robot State](robot-state.md) |
| `config` | `ConfigClient` | `h2.config.config_client` | [Config](config.md) |
| `bashrunner` | `BashRunnerClient` | `h2.bashrunner.bashrunner_client` | [Bash Runner](bash-runner.md) |
| `robot_type_service` | `RobotTypeClient` | `h2.robot_type.robot_type_client` | [Robot Type](robot-type.md) |
| `rm_con` | `RemoteConnectionClient` | `h2.remote_connection.remote_connection_client` | [Remote Connection](remote-connection.md) |
| `videohub`, `audiohub`, `basic_demarcate`, `dex3_msg_controller`, `gas_sensor`, `slam_operate` | none | | not exposed, see [below](#not-available-over-webrtc) |

All module paths are relative to `unitree_webrtc_sdk.`. The virtual remote is on [Wireless Controller](wireless-controller.md).

`robot_state`, `config`, `rm_con`, `motion_switcher` and the wireless controller are the same services as on Go2; the H2 modules re-export the Go2 clients. `arm`, `gpt` and `bashrunner` are the same as on [G1](../g1/index.md), `voice` the same as on [R1](../r1/index.md) and G1.

### Common service behaviour

| Behaviour | Services |
|---|---|
| Answer api_id 1 (`GetServerApiVersion`) with their version string; unknown api_ids give `3203` | `sport`, `motion_switcher`, `robot_state`, `config`, `robot_type_service` |
| Answer api_id 1 and unknown api_ids with `3103` (the service has no version) | `arm` |
| Do not answer api_id 1 or unknown api_ids at all (client timeout `3104`) | `voice`, `bashrunner`, `rm_con` |
| Answer every request, including unknown api_ids, with code 0 and a status in the payload; the client turns `"failed"` into `1` | `gpt` |

## Motion in short

H2 is driven through FSM states with `LocoClient.SetFsmId` and its helpers. From power-on the sequence is **Damp → FixStand → HybridWalk**. Passive, FixStand and the other fixed states have no balance control: keep the robot supported (hoist or gantry) until it walks. `SetFsmId` always answers 0; the robot's state on `rt/sportmodestate` shows whether it switched. H2 has three walking controllers: HybridWalk (601) and PhaseWalk (703) follow velocity commands, WalkNew (701) only the remote sticks. Upper-body gestures are a separate service ([Arm](arm.md)) and run in PhaseWalk; whole-body dances are on [Loco](loco.md#dances).

```python
from unitree_webrtc_sdk.h2.loco.h2_loco_client import LocoClient
from unitree_webrtc_sdk.h2.loco.h2_loco_state import LocoStateMonitor

loco = LocoClient()
loco.Init()
mon = LocoStateMonitor().Start(lambda fsm_id, name: print("fsm:", fsm_id, name))

loco.Damp()
loco.FixStand();   mon.WaitFor(4)
loco.HybridWalk(); mon.WaitFor(601)          # lower the robot to the floor
loco.Move(0.6, 0.0, 0.0)                     # 1 s forward
loco.StopMove()
```

## Topics

| Topic | Content | Page |
|---|---|---|
| `rt/sportmodestate` → `rt/lf/sportmodestate` | Current FSM state (`fsm_id`, `fsm_mode`) | [Topics](topics.md#rtsportmodestate), [Loco](loco.md#locostatemonitor) |
| `rt/lowstate` → `rt/lf/lowstate` | IMU and motor states (low rate) | [Topics](topics.md#rtlowstate) |
| `rt/lf/bmsstate` | Battery | [Topics](topics.md#rtlfbmsstate) |
| `rt/lf/mainboardstate` | Main board temperature, fans | [Topics](topics.md#rtlfmainboardstate) |
| `rt/lf/secondary_imu` | Second IMU | [Topics](topics.md#rtlfsecondary_imu) |
| `rt/lf/battery_alarm` | Battery alarm text | [Topics](topics.md) |
| `rt/arm/action/state` | Current gesture | [Arm](arm.md#action-state-topic) |
| `rt/audio_msg/filter` | Speaker playback start / end | [Audio & VUI](audio.md#playback-state-topic) |
| `rt/gptflowfeedback` | Voice assistant answers | [GPT](gpt.md#rtgptflowfeedback) |
| `rt/servicestate` | Service status reports | [Robot State](robot-state.md) |
| `rt/selftest` | Self-test output | [Bash Runner](bash-runner.md#self-test) |
| `rt/wirelesscontroller` | Virtual remote (publish) | [Wireless Controller](wireless-controller.md) |

The complete list, with fields, is on [Topics](topics.md).

## Not available over WebRTC

- `rt/lowcmd` (low-level motor control), `rt/arm_sdk` (arm joint control) and the full-rate `rt/lowstate` / `rt/sportmodestate`.
- The head camera: `videohub` and the WebRTC video track are not supported for H2 in this release.
- WebRTC audio tracks and the audio hub: H2 has no `audiohub` service. Speech and WAV files on the robot play through [Audio & VUI](audio.md).
- `voice` PlayStream (1003): it needs a binary payload that the bridge does not forward. ASR (1002) is not served.
- The Go2-style `vui` service is not reachable over WebRTC on H2: volume, LED and the voice assistant settings are in [Audio & VUI](audio.md).
- Lidar and point-cloud topics.

Not exposed by the SDK:

- the `robot_type_service` setters (api_ids 1002 and 1004), the `basic_demarcate` service and the `bashrunner` calibration commands: they rewrite the robot's motor configuration or calibration;
- `dex3_msg_controller` (Dex3 hands), `gas_sensor` and `slam_operate` (mapping and navigation);
- the `sport` trajectory, teleoperation and start-pose calls (api_ids 7201, 7203, 7204), see [Loco](loco.md#not-exposed).

## Examples

The repository's `examples/h2/` folder has `loco_client.py` (interactive motion menu, dances), `arm_action_client.py` (gestures and taught actions), `audio_client.py` (speech, volume, LED) and `lowstate.py` (IMU, motor and battery state). `examples/common/` covers async use, several robots and fault reports.
