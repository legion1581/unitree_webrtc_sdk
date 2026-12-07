# Unitree R1

R1 Air, Pro and EDU are supported on the latest firmware. The full API reference (every api_id, request and response, error code and topic) is in this section, starting with the [R1 overview](index.md).

## Connecting

Local connections need the robot's AES-128 key (`aes_key`, 32 hex chars):

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize

conn = RobotConnection(ip="192.168.123.161", aes_key="<32 hex chars>", robot="R1").connect()
ChannelFactoryInitialize(conn)
```

## Services

| Module | Client | Service |
|---|---|---|
| `r1.loco` | `LocoClient`, `LocoStateMonitor` | FSM states, walking, dances, get up / lie down |
| `r1.arm` | `R1ArmActionClient`, `ArmActionStateMonitor` | upper-body gestures, taught actions |
| `r1.audio` | `AudioClient` | speech (TTS), volume, head LED, voice assistant settings, WAV playback |
| `r1.audiohub` | `AudioPlayer`, `AudioHubClient` | play local files; audio library |
| `r1.gpt` | `GptClient` | voice assistant: questions, persona, knowledge base, voices |
| `comm.motion_switcher` | `MotionSwitcherClient` | motion-control mode, silent boot |
| `r1.robot_state` | `RobotStateClient` | service list / switch, state report rate |
| `r1.config` | `ConfigClient` | robot key/value configuration store |
| `r1.bashrunner` | `BashRunnerClient` | serial number, firmware / hardware version, remote id, self test |
| `r1.robot_type` | `RobotTypeClient` | body variant, peripheral version |
| `r1.video` | `VideoClient` | head camera snapshot (JPEG) |
| `r1.remote_connection` | `RemoteConnectionClient` | remote (cloud) access switch |
| `r1.wireless_controller` | `WirelessController` | virtual joystick / remote buttons |
| `media` | `VideoStream` | live head camera |

## Motion

The robot is driven through FSM states. From power-on (ZeroTorque, 0) the sequence is Damp → Stance → Start. ZeroTorque, Damp and Stance have no balance control: keep the robot supported until it is walking.

```python
from unitree_webrtc_sdk.r1.loco.r1_loco_client import LocoClient
from unitree_webrtc_sdk.r1.loco.r1_loco_state import LocoStateMonitor

loco = LocoClient()
loco.SetTimeout(5.0)
loco.Init()
mon = LocoStateMonitor().Start(lambda fsm_id, name: print("fsm:", fsm_id, name))

loco.Damp()                                 # 1
loco.Stance()                               # 4, locked stand
mon.WaitFor(4)
loco.Start()                                # 811, walking (Air: 830)
loco.Move(0.4, 0.0, 0.0)                    # vx fwd, vy left, yaw rate (+ = left), 1 s
loco.Move(0.4, 0.0, 0.0, True)              # ... until the next command
loco.StopMove()
```

`SetFsmId` answers 1001 when the target can't be reached from the current state. Dances start from Stance; call `Dance` right after `Stance`, since Stance alone does not balance:

```python
from unitree_webrtc_sdk.r1.loco.r1_loco_api import R1_FSM_KUNG_FU

loco.Stance()
loco.Dance(R1_FSM_KUNG_FU)                  # 602, 603, 604, 607, 608
```

`StandUp2Lie` (702) lays the robot on its back and ends in Damp; `Stance` then `Lie2StandUp` (701) gets it up and into walking (811). `SitDown` (7) sits the robot down on a chair behind it, from Stance (from Locomotion it returns 1001); `Start` stands it up again.

`rt/sportmodestate` reports the current FSM id; `GetFsmId` answers 7304 in transitional states (MoveTo, Keep, SitDown). While the robot sits, `rt/sportmodestate` pauses: no frames arrive until it leaves SitDown, and `LocoStateMonitor.age` grows.

### Arm gestures

Gestures run while walking (after `Start()`):

```python
from unitree_webrtc_sdk.r1.arm.r1_arm_action_api import action_map
from unitree_webrtc_sdk.r1.arm.r1_arm_action_client import R1ArmActionClient

arm = R1ArmActionClient()
arm.Init()
arm.ExecuteAction(action_map["clap"])       # returns when the gesture has finished
arm.ExecuteAction(action_map["hands up"])   # holds the final pose ...
arm.ExecuteAction(99)                       # ... until released (or after 20 s)
code, (presets, taught) = arm.GetActionList()
arm.ExecuteCustomAction(taught[0]["name"])
```

Taught actions are recorded with `StartTeach(name)`, a `TeachHeartbeat()` every second, then `StopTeach()`.

## Voice and audio

```python
from unitree_webrtc_sdk.r1.audio.r1_audio_client import AudioClient
from unitree_webrtc_sdk.r1.audiohub.audio_player import AudioPlayer

audio = AudioClient()
audio.Init()
audio.TtsMaker("Hello, I am R1.", 1)        # speaker_id 0 = Chinese, 1 = English
audio.SetVolume(60)                         # 0..100
audio.LedControl(0, 128, 255)

player = AudioPlayer()
player.Play("greeting.mp3")                 # returns when the robot has finished playing
```

`AudioPlayer` converts the file to a 16 kHz mono WAV (at most 10 MB and 3 minutes), uploads it to the robot's audio library (`AudioHubClient`), plays it and removes it again (`keep=True` keeps it). R1 has no WebRTC audio tracks, so `unitree_webrtc_sdk.media.AudioPlayer` / `AudioReceiver` do not apply. Playback start and end are published on `rt/audio_msg/filter` (`{"play_state": 1 | 0}`).

## Topics

| Topic | Content |
|---|---|
| `rt/lf/sportmodestate` | `fsm_id`, `fsm_mode`, `task_id`, `task_time` |
| `rt/lf/lowstate` | IMU and motor states |
| `rt/lf/bmsstate` | battery |
| `rt/lf/mainboardstate` | main board temperature, fans |
| `rt/lf/secondary_imu` | second IMU |
| `rt/arm/action/state` | current gesture: `{"holding", "id", "name"}` |
| `rt/audio_msg/filter` | speaker playback state |
| `rt/gptflowfeedback` | voice assistant answer stream |
| `rt/servicestate` | service list |

`ChannelSubscriber("rt/lowstate")` and `ChannelSubscriber("rt/sportmodestate")` work as with DDS.

## Examples

`examples/r1/` has one script per area:

| Example | |
|---|---|
| `loco_client.py` | interactive motion menu |
| `arm_action_client.py` | gestures and taught actions |
| `audio_client.py` | speech, volume, LED |
| `lowstate.py` | IMU, motor and battery state |
