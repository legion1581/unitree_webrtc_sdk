# As2

API reference for Unitree **As2** (Air, Pro, X, EDU) on its latest firmware.

## Requirements

| | |
|---|---|
| Connection | `LocalAP`, `LocalSTA` or `Remote`; see [Getting Started](../getting-started.md#connection-methods) |
| AES key | **Required** for `LocalAP` and `LocalSTA`: the robot's AES-128 key as 32 hex chars (`aes_key=`). See [The AES key](../getting-started.md#the-aes-key). |
| Peers | More than one WebRTC client can be connected at the same time. Every client receives the topics and can call the services; their commands are not coordinated. |
| Motion mode | `ai`, the only mode. `sport` is served only while it is active (the default at boot). |
| `RobotConnection(robot=...)` | **`"As2"`** (the default is `"Go2"`). With `RobotConnection.from_env()`, set `UNITREE_ROBOT=As2` or pass `robot="As2"`. |

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="As2").connect()   # STA
# conn = RobotConnection(method="LocalAP", aes_key="<32 hex chars>", robot="As2").connect()  # robot hotspot
ChannelFactoryInitialize(conn)
```

Every client below exists as a blocking class (`SportClient`) and an async twin with the same methods (`AsyncSportClient`). Every client accepts `connection=` as its first argument and needs `Init()` before use. The pages document the blocking signatures.

## Services

| Service | Client class | Module | Page |
|---|---|---|---|
| `sport` | `SportClient`, `SportStateMonitor` | `as2.sport.sport_client`, `as2.sport.sport_state` | [Sport](sport.md) |
| `voice` | `AudioClient` | `as2.audio.audio_client` | [Audio](audio.md) |
| `vui` | `VuiClient` | `as2.vui.vui_client` | [VUI](vui.md) |
| `audiohub` | `AudioHubClient` | `as2.audiohub.audiohub_client` | [Audio Hub](audio-hub.md) |
| `motion_switcher` | `MotionSwitcherClient` | `comm.motion_switcher.motion_switcher_client` | [Motion Switcher](motion-switcher.md) |
| `videohub` | `VideoClient` | `as2.video.video_client` | [Video](video.md) |
| `robot_state` | `RobotStateClient` | `as2.robot_state.robot_state_client` | [Robot State](robot-state.md) |
| `config` | `ConfigClient` | `as2.config.config_client` | [Config](config.md) |
| `bashrunner`, `assistant_recorder` | `BashRunnerClient`, `AssistantRecorderClient` | `as2.bashrunner.bashrunner_client` | [Bash Runner](bash-runner.md) |
| `robot_type_service` | `RobotTypeClient` | `as2.robot_type.robot_type_client` | [Robot Type](robot-type.md) |
| `fourg_agent` | `FourGClient` | `as2.fourg.fourg_client` | [4G](4g.md) |
| `rm_con` | `RemoteConnectionClient` | `as2.remote_connection.remote_connection_client` | [Remote Connection](remote-connection.md) |
| `basic_demarcate` | none | | not exposed, see [below](#not-available-over-webrtc) |

All module paths are relative to `unitree_webrtc_sdk.`. The live camera and the WebRTC audio tracks (`VideoStream`, `AudioReceiver`, `AudioPlayer` in `unitree_webrtc_sdk.media`) are on [Media](media.md). The virtual remote is on [Wireless Controller](wireless-controller.md).

`vui`, `audiohub`, `videohub`, `robot_state`, `config`, `bashrunner`, `assistant_recorder`, `fourg_agent`, `rm_con`, `motion_switcher` and the wireless controller are the same services as on [Go2](../go2/index.md); the As2 modules re-export the Go2 clients (`vui` without the switch and GPS calls As2 does not have). `voice` and `robot_type_service` are the same as on [R1](../r1/index.md) and [G1](../g1/index.md).

### Common service behaviour

| Behaviour | Services |
|---|---|
| Answer api_id 1 (`GetServerApiVersion`) with their version string; unknown api_ids give `3203` | `sport`, `motion_switcher`, `robot_state`, `config`, `robot_type_service` |
| Do not answer api_id 1 or unknown api_ids at all (client timeout `3104`) | `voice`, `vui`, `audiohub`, `videohub`, `bashrunner`, `rm_con` |

## Motion in short

As2 starts standing in NORMAL_WALK (FSM 3), the walking state. `Move` drives it there; `SwitchGait` selects walk, run or climb; the gestures, special gaits and posture calls all return to NORMAL_WALK. `Damp()` drops the robot at once, `RecoveryStand()` gets it up again.

```python
import time
from unitree_webrtc_sdk.as2.sport.sport_api import AS2_GAIT_RUN, AS2_FSM_SPORT_MODE
from unitree_webrtc_sdk.as2.sport.sport_client import SportClient
from unitree_webrtc_sdk.as2.sport.sport_state import SportStateMonitor

sport = SportClient()
sport.SetTimeout(10.0)
sport.Init()
mon = SportStateMonitor().Start(lambda fsm_id, name: print("fsm:", fsm_id, name))

t0 = time.time()
while time.time() - t0 < 2:          # each Move lasts about 1 s: resend at 10 Hz
    sport.Move(0.5, 0.0, 0.0)
    time.sleep(0.1)
sport.SwitchGait(AS2_GAIT_RUN); mon.WaitFor(AS2_FSM_SPORT_MODE, 3)
sport.BalanceStand()                 # back to NORMAL_WALK
sport.Greeting()                     # returns when finished
```

## Topics

| Topic | Content | Page |
|---|---|---|
| `rt/sportmodestate` → `rt/lf/sportmodestate` | FSM state (`mode`, `progress`), odometry, velocity, IMU | [Topics](topics.md#rtsportmodestate), [Sport](sport.md#sportstatemonitor) |
| `rt/lowstate` → `rt/lf/lowstate` | IMU and motor states (low rate) | [Topics](topics.md#rtlowstate) |
| `rt/lf/bmsstate` | Battery | [Topics](topics.md#rtlfbmsstate) |
| `rt/audiohub/player/state` | Audio hub player state | [Audio Hub](audio-hub.md) |
| `rt/servicestate` | Service status reports | [Robot State](robot-state.md) |
| `rt/selftest` | Self-test output | [Bash Runner](bash-runner.md) |
| `rt/wirelesscontroller` | Virtual remote (publish) | [Wireless Controller](wireless-controller.md) |

The complete list, with fields, is on [Topics](topics.md).

## Not available over WebRTC

- `rt/lowcmd` (low-level motor control) and the full-rate `rt/lowstate` / `rt/sportmodestate`.
- `rt/audio_msg` (speech recognition results and the `voice` playback state) is not forwarded.
- `voice` PlayStream (1003): it needs a binary payload that the bridge does not forward. Play files with the audio hub or the WebRTC [`AudioPlayer`](media.md#audioplayer). ASR (1002) is not served.
- The Go2 services `obstacles_avoid`, `uwbswitch`, `pet`, `programming_actuator` and `gpt` do not exist on As2.

Not exposed by the SDK:

- the `robot_type_service` setters (api_ids 1002 and 1004), the `basic_demarcate` service and the `bashrunner` calibration commands: they rewrite the robot's motor configuration or calibration.

## Examples

The repository's `examples/as2/` folder has `sport_client.py` (interactive motion menu), `audio_client.py` (speech, volume, light), `front_camera.py` (snapshot and live video) and `lowstate.py` (IMU, motor and battery state). `examples/common/` covers async use, several robots and fault reports.
