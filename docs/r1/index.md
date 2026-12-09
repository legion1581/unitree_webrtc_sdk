# R1

API reference for Unitree **R1** (Air, Pro, EDU) on its latest firmware.

## Requirements

| | |
|---|---|
| Connection | `LocalAP`, `LocalSTA` or `Remote`; see [Getting Started](../getting-started.md#connection-methods) |
| AES key | **Required** for `LocalAP` and `LocalSTA`: the robot's AES-128 key as 32 hex chars (`aes_key=`). See [The AES key](../getting-started.md#the-aes-key). |
| Peers | One WebRTC client at a time. Close the Unitree app first, otherwise `connect()` raises `RobotBusyError`. |
| Motion mode | `ai`, the only mode (`SelectMode` also accepts `ai_sport`). `sport` is served only while it is active (the default at boot). |
| `RobotConnection(robot=...)` | **`"R1"`** (the default is `"Go2"`). With `RobotConnection.from_env()`, set `UNITREE_ROBOT=R1` or pass `robot="R1"`. |

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="R1").connect()   # STA
# conn = RobotConnection(method="LocalAP", aes_key="<32 hex chars>", robot="R1").connect()  # robot hotspot
ChannelFactoryInitialize(conn)
```

Every client below exists as a blocking class (`LocoClient`) and an async twin with the same methods (`AsyncLocoClient`). Every client accepts `connection=` as its first argument and needs `Init()` before use. The pages document the blocking signatures.

### Editions

| | Air | Pro / EDU |
|---|---|---|
| Walking state after `Start()` | 830 (arms under gesture control: 831) | 811 (arms under gesture control: 816) |
| Dances | Dance1 (602), Dance3 (604), KungFu (607) | also Dance2 (603), Dance5 (608) |

## Services

The bridge forwards exactly these RPC services (`rt/api/<service>/request`).

| Service | Client class | Module | Page |
|---|---|---|---|
| `sport` | `LocoClient` | `r1.loco.r1_loco_client` | [Loco](loco.md) |
| `arm` | `R1ArmActionClient` | `r1.arm.r1_arm_action_client` | [Arm](arm.md) |
| `voice` | `AudioClient` / `VuiClient` | `r1.audio.r1_audio_client` | [Audio & VUI](audio.md) |
| `audiohub` | `AudioHubClient`, `AudioPlayer` | `r1.audiohub.audiohub_client`, `r1.audiohub.audio_player` | [Audio Hub](audio-hub.md) |
| `gpt` | `GptClient` | `r1.gpt.gpt_client` | [GPT](gpt.md) |
| `motion_switcher` | `MotionSwitcherClient` | `comm.motion_switcher.motion_switcher_client` | [Motion Switcher](motion-switcher.md) |
| `videohub` | `VideoClient` | `r1.video.video_client` | [Video](video.md) |
| `robot_state` | `RobotStateClient` | `r1.robot_state.robot_state_client` | [Robot State](robot-state.md) |
| `config` | `ConfigClient` | `r1.config.config_client` | [Config](config.md) |
| `bashrunner` | `BashRunnerClient` | `r1.bashrunner.bashrunner_client` | [Bash Runner](bash-runner.md) |
| `robot_type_service` | `RobotTypeClient` | `r1.robot_type.robot_type_client` | [Robot Type](robot-type.md) |
| `rm_con` | `RemoteConnectionClient` | `r1.remote_connection.remote_connection_client` | [Remote Connection](remote-connection.md) |
| `basic_demarcate` | none | | not exposed, see [below](#not-available-over-webrtc) |

All module paths are relative to `unitree_webrtc_sdk.`. The live camera stream (`VideoStream` in `unitree_webrtc_sdk.media`) is on [Media](media.md). Local audio files play through the audio hub with [`AudioPlayer`](audio-hub.md#audioplayer). The virtual remote is on [Wireless Controller](wireless-controller.md).

`robot_state`, `config`, `rm_con`, `motion_switcher`, `videohub` and the wireless controller are the same services as on Go2; the R1 modules re-export the Go2 clients.

### Common service behaviour

| Behaviour | Services |
|---|---|
| Answer api_id 1 (`GetServerApiVersion`) with their version string; unknown api_ids give `3203` | `sport`, `motion_switcher`, `robot_state`, `config`, `robot_type_service` |
| Answer api_id 1 and unknown api_ids with `3103` (the service has no version) | `arm` |
| Do not answer api_id 1 or unknown api_ids at all (client timeout `3104`) | `voice`, `audiohub`, `videohub`, `bashrunner`, `rm_con` |
| Answer every request, including unknown api_ids, with code 0 and a status in the payload; the client turns `"failed"` into `1` | `gpt` |

## Motion in short

R1 is driven through FSM states with `LocoClient.SetFsmId` and its helpers. From power-on (ZeroTorque) the sequence is **Damp → Stance → Start**. ZeroTorque, Damp and Stance have no balance control: keep the robot supported (hoist or stand) until it walks. Upper-body gestures are a separate service ([Arm](arm.md)) and run while walking.

```python
from unitree_webrtc_sdk.r1.loco.r1_loco_client import LocoClient
from unitree_webrtc_sdk.r1.loco.r1_loco_state import LocoStateMonitor

loco = LocoClient()
loco.Init()
mon = LocoStateMonitor().Start(lambda fsm_id, name: print("fsm:", fsm_id, name))

loco.Damp()
loco.Stance(); mon.WaitFor(4)
loco.Start();  mon.WaitFor((811, 830))
loco.Move(0.4, 0.0, 0.0)            # 1 s forward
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

- `rt/lowcmd` (low-level motor control), `rt/arm_sdk` (arm joint control) and the full-rate `rt/lowstate` / `rt/sportmodestate`.
- Lidar and SLAM topics.
- WebRTC audio tracks (`unitree_webrtc_sdk.media.AudioReceiver` / `media.AudioPlayer`). Play audio with the R1 [`AudioPlayer`](audio-hub.md#audioplayer). See [Media](media.md).
- `sport` api_ids other than 7001, 7101 and 7105 (they return `3203`). There is no `WaveHand` / `ShakeHand` on `sport`: gestures are the [Arm](arm.md) service.
- `voice` PlayStream (1003): it needs a binary payload that the bridge does not forward. Play files with [`AudioPlayer`](audio-hub.md#audioplayer) instead. ASR (1002) is not served.
- The Go2-style `vui` service is not reachable over WebRTC on R1: volume, LED and the voice assistant settings are in [Audio & VUI](audio.md).
- The Go2 services `obstacles_avoid`, `uwbswitch`, `pet`, `programming_actuator`, `fourg_agent` and `assistant_recorder` do not exist on R1.

Not exposed by the SDK, because they rewrite the robot's motor configuration or calibration:

- the `robot_type_service` setters (api_ids 1002 and 1004),
- the `basic_demarcate` service,
- the `bashrunner` calibration and command scripts.

## Examples

The repository's `examples/r1/` folder has `loco_client.py` (interactive motion menu), `arm_action_client.py` (gestures and taught actions), `audio_client.py` (speech, volume, LED) and `lowstate.py` (IMU, motor and battery state). `examples/common/` covers async use, several robots and fault reports.
