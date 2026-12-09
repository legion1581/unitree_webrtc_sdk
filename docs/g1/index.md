# G1

API reference for Unitree **G1** (Air, EDU) on its latest firmware.

## Requirements

| | |
|---|---|
| Connection | `LocalAP`, `LocalSTA` or `Remote`; see [Getting Started](../getting-started.md#connection-methods) |
| AES key | **Required** for `LocalAP` and `LocalSTA`: the robot's AES-128 key as 32 hex chars (`aes_key=`). See [The AES key](../getting-started.md#the-aes-key). |
| Peers | One WebRTC client at a time. Close the Unitree app first, otherwise `connect()` raises `RobotBusyError`. |
| Motion mode | `ai`, the only mode (`SelectMode` also accepts `ai_sport`). `sport` is served only while it is active (the default at boot). |
| `RobotConnection(robot=...)` | **`"G1"`** (the default is `"Go2"`). With `RobotConnection.from_env()`, set `UNITREE_ROBOT=G1` or pass `robot="G1"`. |

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="G1").connect()   # STA
# conn = RobotConnection(method="LocalAP", aes_key="<32 hex chars>", robot="G1").connect()  # robot hotspot
ChannelFactoryInitialize(conn)
```

Every client below exists as a blocking class (`LocoClient`) and an async twin with the same methods (`AsyncLocoClient`). Every client accepts `connection=` as its first argument and needs `Init()` before use. The pages document the blocking signatures.

### Arm builds

G1 comes with 23, 27 or 29 joints (`rt/lowstate.mode_machine` 4, 6 or 5). Most of the API is the same; these parts differ:

| | 23 joints | 27 joints | 29 joints (3-joint waist) |
|---|---|---|---|
| Walking state after `Start()` | 500 | 500 | 501 |
| Arm presets not offered | 20, 21, 28, 29, 30, 36 | 31, 32, 35 | 31, 32, 35 |

## Services

The bridge forwards exactly these RPC services (`rt/api/<service>/request`).

| Service | Client class | Module | Page |
|---|---|---|---|
| `sport` | `LocoClient` | `g1.loco.g1_loco_client` | [Loco](loco.md) |
| `arm` | `G1ArmActionClient` | `g1.arm.g1_arm_action_client` | [Arm](arm.md) |
| `voice` | `AudioClient` / `VuiClient` | `g1.audio.g1_audio_client` | [Audio & VUI](audio.md) |
| `audiohub` | `AudioHubClient`, `AudioPlayer` | `g1.audiohub.audiohub_client`, `g1.audiohub.audio_player` | [Audio Hub](audio-hub.md) |
| `gpt` | `GptClient` | `g1.gpt.gpt_client` | [GPT](gpt.md) |
| `motion_switcher` | `MotionSwitcherClient` | `comm.motion_switcher.motion_switcher_client` | [Motion Switcher](motion-switcher.md) |
| `videohub` | `VideoClient` | `g1.video.video_client` | [Video](video.md) |
| `robot_state` | `RobotStateClient` | `g1.robot_state.robot_state_client` | [Robot State](robot-state.md) |
| `config` | `ConfigClient` | `g1.config.config_client` | [Config](config.md) |
| `bashrunner` | `BashRunnerClient` | `g1.bashrunner.bashrunner_client` | [Bash Runner](bash-runner.md) |
| `robot_type_service` | `RobotTypeClient` | `g1.robot_type.robot_type_client` | [Robot Type](robot-type.md) |
| `rm_con` | `RemoteConnectionClient` | `g1.remote_connection.remote_connection_client` | [Remote Connection](remote-connection.md) |
| `basic_demarcate`, `dex3_msg_controller`, `action_store`, `slam_operate`, `waist_pitch_demarcate` | none | | not exposed, see [below](#not-available-over-webrtc) |

All module paths are relative to `unitree_webrtc_sdk.`. The live camera stream (`VideoStream` in `unitree_webrtc_sdk.media`) is on [Media](media.md). Local audio files play through the audio hub with [`AudioPlayer`](audio-hub.md#audioplayer). The virtual remote is on [Wireless Controller](wireless-controller.md).

`robot_state`, `config`, `rm_con`, `motion_switcher`, `videohub` and the wireless controller are the same services as on Go2; the G1 modules re-export the Go2 clients. `voice`, `audiohub` and `robot_type_service` are the same as on [R1](../r1/index.md).

### Common service behaviour

| Behaviour | Services |
|---|---|
| Answer api_id 1 (`GetServerApiVersion`) with their version string; unknown api_ids give `3203` | `sport`, `motion_switcher`, `robot_state`, `config`, `robot_type_service` |
| Answer api_id 1 and unknown api_ids with `3103` (the service has no version) | `arm` |
| Do not answer api_id 1 or unknown api_ids at all (client timeout `3104`) | `voice`, `audiohub`, `videohub`, `bashrunner`, `rm_con` |
| Answer every request, including unknown api_ids, with code 0 and a status in the payload; the client turns `"failed"` into `1` | `gpt` |

## Motion in short

G1 is driven through FSM states with `LocoClient.SetFsmId` and its helpers. From power-on (ZeroTorque) the sequence is **Damp → StandUp → Start**. ZeroTorque, Damp and StandUp have no balance control: keep the robot supported (hoist or stand) until it walks. `SetFsmId` always answers 0; the robot's state on `rt/sportmodestate` shows whether it switched. Upper-body gestures are a separate service ([Arm](arm.md)) and run while walking; whole-body motions are [mimic motions](loco.md#mimic-motions).

```python
from unitree_webrtc_sdk.g1.loco.g1_loco_client import LocoClient
from unitree_webrtc_sdk.g1.loco.g1_loco_state import LocoStateMonitor

loco = LocoClient()
loco.Init()
mon = LocoStateMonitor().Start(lambda fsm_id, name: print("fsm:", fsm_id, name))

loco.Damp()
loco.StandUp(); mon.WaitFor(4)
loco.Start();   mon.WaitFor((500, 501))
loco.Move(0.3, 0.0, 0.0)            # 1 s forward
loco.StopMove()
```

## Topics

| Topic | Content | Page |
|---|---|---|
| `rt/sportmodestate` → `rt/lf/sportmodestate` | Current FSM state (`fsm_id`) | [Topics](topics.md#rtsportmodestate), [Loco](loco.md#locostatemonitor) |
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

- `rt/lowcmd`, `rt/user_lowcmd` (low-level motor control), `rt/arm_sdk` (arm joint control) and the full-rate `rt/lowstate` / `rt/sportmodestate`. `SwitchToUserCtrl` therefore falls back to Damp at once.
- Lidar and point-cloud topics.
- WebRTC audio tracks (`unitree_webrtc_sdk.media.AudioReceiver` / `media.AudioPlayer`). Play audio with the G1 [`AudioPlayer`](audio-hub.md#audioplayer). See [Media](media.md).
- `voice` PlayStream (1003): it needs a binary payload that the bridge does not forward. Play files with [`AudioPlayer`](audio-hub.md#audioplayer) instead. ASR (1002) is not served.
- The Go2-style `vui` service is not reachable over WebRTC on G1: volume, LED and the voice assistant settings are in [Audio & VUI](audio.md).
- The Go2 services `obstacles_avoid`, `uwbswitch`, `pet`, `programming_actuator`, `fourg_agent` and `assistant_recorder` do not exist on G1.

Not exposed by the SDK:

- the `robot_type_service` setters (api_ids 1002 and 1004), the `basic_demarcate` service and the `bashrunner` calibration commands: they rewrite the robot's motor configuration or calibration;
- `dex3_msg_controller` (Dex3 hands), `action_store` (app store) and `slam_operate` (mapping and navigation).

## Examples

The repository's `examples/g1/` folder has `loco_client.py` (interactive motion menu, mimic motions), `arm_action_client.py` (gestures and taught actions), `audio_client.py` (speech, volume, LED), `lowstate.py` (IMU, motor and battery state) and `head_camera.py` (snapshot and live video). `examples/common/` covers async use, several robots and fault reports.
