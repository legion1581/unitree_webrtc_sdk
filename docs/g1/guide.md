# Unitree G1

G1 Air and EDU are supported on the latest firmware. The full API reference (every api_id, request and response, error code and topic) is in this section, starting with the [G1 overview](index.md).

## Connecting

Local connections need the robot's AES-128 key (`aes_key`, 32 hex chars):

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize

conn = RobotConnection(ip="192.168.123.161", aes_key="<32 hex chars>", robot="G1").connect()
ChannelFactoryInitialize(conn)
```

## Services

| Module | Client | Service |
|---|---|---|
| `g1.loco` | `LocoClient`, `LocoStateMonitor` | FSM states, walking, running, squat, get up, upper-body tasks, mimic motions |
| `g1.arm` | `G1ArmActionClient`, `ArmActionStateMonitor` | upper-body gestures, taught actions |
| `g1.audio` | `AudioClient` | speech (TTS), volume, head LED, voice assistant settings, WAV playback |
| `g1.audiohub` | `AudioPlayer`, `AudioHubClient` | play local files; audio library |
| `g1.gpt` | `GptClient` | voice assistant: questions, speech, persona, knowledge base, tour-guide stops, voices |
| `comm.motion_switcher` | `MotionSwitcherClient` | motion-control mode, silent boot |
| `g1.robot_state` | `RobotStateClient` | service list / switch, state report rate |
| `g1.config` | `ConfigClient` | robot key/value configuration store |
| `g1.bashrunner` | `BashRunnerClient` | serial number, firmware / hardware version, remote id, self test |
| `g1.robot_type` | `RobotTypeClient` | body variant, peripheral version |
| `g1.video` | `VideoClient` | head camera snapshot (JPEG) |
| `g1.remote_connection` | `RemoteConnectionClient` | remote (cloud) access switch |
| `g1.wireless_controller` | `WirelessController` | virtual joystick / remote buttons |
| `media` | `VideoStream` | live head camera |

## Motion

The robot is driven through FSM states. From power-on (ZeroTorque, 0) the sequence is Damp → StandUp → Start. ZeroTorque, Damp and StandUp (LockStand) have no balance control: keep the robot supported until it is walking.

```python
from unitree_webrtc_sdk.g1.loco.g1_loco_client import LocoClient
from unitree_webrtc_sdk.g1.loco.g1_loco_state import LocoStateMonitor

loco = LocoClient()
loco.SetTimeout(5.0)
loco.Init()
mon = LocoStateMonitor().Start(lambda fsm_id, name: print("fsm:", fsm_id, name))

loco.Damp()                                 # 1
loco.StandUp()                              # 4, locked stand
mon.WaitFor(4)
loco.Start()                                # 501 walking (29 joints; 500 on 23 / 27 joints)
mon.WaitFor((500, 501))
loco.Move(0.3, 0.0, 0.0)                    # vx fwd, vy left, yaw rate (+ = left), 1 s
loco.Move(0.3, 0.0, 0.0, True)              # ... until the next command
loco.StopMove()
```

`SetFsmId` always answers 0, also when the robot does not allow the change; `rt/sportmodestate` (`LocoStateMonitor`) shows whether the robot switched.

- `Run()` (802) walks and runs; `SetSpeedMode(0..3)` sets the top speed (1.0 to 3.0 m/s). `Start()` returns to normal walking.
- `StandUp2Squat()` squats down and ends in Damp; `Squat2StandUp()` right after stands up again into 802.
- `GetUp()` (1001), from Damp, stands the robot up from lying face up or face down and ends in 802.
- `WaveHand()` and `ShakeHand()` are short upper-body tasks while walking.

### Mimic motions

Whole-body motions (greetings, gestures, dances) from the robot's motion library. Play one while the robot stands still:

```python
code, motions = loco.GetMimicMotions()      # {507: {"name": "hello_left_hand", "duration": 4.1}, ...}
loco.PlayMimicMotion(516)                   # bow; ends in 802
```

### Arm gestures

Gestures run while walking or running:

```python
from unitree_webrtc_sdk.g1.arm.g1_arm_action_api import action_map
from unitree_webrtc_sdk.g1.arm.g1_arm_action_client import G1ArmActionClient

arm = G1ArmActionClient()
arm.Init()
arm.ExecuteAction(action_map["clap"])       # returns when the gesture has finished
arm.ExecuteAction(action_map["hands up"])   # holds the final pose ...
arm.ExecuteAction(99)                       # ... until released (or after 20 s)
code, (presets, taught) = arm.GetActionList()
```

Taught actions are recorded with `StartTeach(name)`, a `TeachHeartbeat()` every second, then `StopTeach()`.

## Voice and audio

```python
from unitree_webrtc_sdk.g1.audio.g1_audio_client import AudioClient
from unitree_webrtc_sdk.g1.audiohub.audio_player import AudioPlayer

audio = AudioClient()
audio.Init()
audio.TtsMaker("Hello, I am G1.", 1)        # speaker_id 0 = Chinese, 1 = English
audio.SetVolume(60)                         # 0..100
audio.LedControl(0, 128, 255)

player = AudioPlayer()
player.Play("greeting.mp3")                 # returns when the robot has finished playing
```

`AudioPlayer` converts the file to a 16 kHz mono WAV (at most 10 MB and 3 minutes), uploads it to the robot's audio library (`AudioHubClient`), plays it and removes it again (`keep=True` keeps it). G1 has no WebRTC audio tracks, so `unitree_webrtc_sdk.media.AudioPlayer` / `AudioReceiver` do not apply. Playback start and end are published on `rt/audio_msg/filter` (`{"play_state": 1 | 0}`).

`GptClient.Say(text)` speaks a text in the voice assistant's voice.

## Topics

| Topic | Content |
|---|---|
| `rt/lf/sportmodestate` | `fsm_id`, `fsm_mode`, `task_id`, `task_time` |
| `rt/lf/lowstate` | IMU and motor states, arm build (`mode_machine`) |
| `rt/lf/bmsstate` | battery |
| `rt/lf/mainboardstate` | main board temperature, fans |
| `rt/lf/secondary_imu` | second IMU |
| `rt/arm/action/state` | current gesture: `{"holding", "id", "name"}` |
| `rt/audio_msg/filter` | speaker playback state |
| `rt/gptflowfeedback` | voice assistant answer stream |
| `rt/servicestate` | service list |

`ChannelSubscriber("rt/lowstate")` and `ChannelSubscriber("rt/sportmodestate")` work as with DDS.

## Examples

`examples/g1/` has one script per area:

| Example | |
|---|---|
| `loco_client.py` | interactive motion menu, mimic motions |
| `arm_action_client.py` | gestures and taught actions |
| `audio_client.py` | speech, volume, LED |
| `lowstate.py` | IMU, motor and battery state |
| `head_camera.py` | head camera snapshot and live video |
