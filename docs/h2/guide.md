# Unitree H2

H2 is supported on the latest firmware. The full API reference (every api_id, request and response, error code and topic) is in this section, starting with the [H2 overview](index.md).

## Connecting

Local connections need the robot's AES-128 key (`aes_key`, 32 hex chars):

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize

conn = RobotConnection(ip="192.168.123.161", aes_key="<32 hex chars>", robot="H2").connect()
ChannelFactoryInitialize(conn)
```

## Services

| Module | Client | Service |
|---|---|---|
| `h2.loco` | `LocoClient`, `LocoStateMonitor` | FSM states, three walking controllers, lie down, get up, handshake, dances |
| `h2.arm` | `H2ArmActionClient`, `ArmActionStateMonitor` | upper-body gestures, taught actions |
| `h2.audio` | `AudioClient` | speech (TTS), volume, LED, voice assistant settings, WAV playback |
| `h2.gpt` | `GptClient` | voice assistant: questions, speech, persona, knowledge base, voices |
| `comm.motion_switcher` | `MotionSwitcherClient` | motion-control mode, silent boot |
| `h2.robot_state` | `RobotStateClient` | service list / switch, state report rate |
| `h2.config` | `ConfigClient` | robot key/value configuration store |
| `h2.bashrunner` | `BashRunnerClient` | serial number, firmware / hardware version, remote id |
| `h2.robot_type` | `RobotTypeClient` | body variant |
| `h2.remote_connection` | `RemoteConnectionClient` | remote (cloud) access switch |
| `h2.wireless_controller` | `WirelessController` | virtual joystick / remote buttons |

## Motion

The robot is driven through FSM states. From power-on the sequence is Damp → FixStand → HybridWalk. Passive (1) and FixStand (4) have no balance control: keep the robot supported until it is walking.

```python
from unitree_webrtc_sdk.h2.loco.h2_loco_client import LocoClient
from unitree_webrtc_sdk.h2.loco.h2_loco_state import LocoStateMonitor

loco = LocoClient()
loco.SetTimeout(5.0)
loco.Init()
mon = LocoStateMonitor().Start(lambda fsm_id, name: print("fsm:", fsm_id, name))

loco.Damp()                                 # 1
loco.FixStand()                             # 4, fixed standing pose
mon.WaitFor(4)
loco.HybridWalk()                           # 601 walking; lower the robot to the floor
mon.WaitFor(601)
loco.Move(0.6, 0.0, 0.0)                    # vx fwd, vy left, yaw rate (+ = left), 1 s
loco.Move(0.6, 0.0, 0.0, True)              # ... until the next command
loco.StopMove()
```

`SetFsmId` always answers 0, also when the robot does not allow the change; `rt/sportmodestate` (`LocoStateMonitor`) shows whether the robot switched. While a dance, a get-up or the handshake runs, `fsm_mode` is 1 and switches are dropped.

- Three walking controllers: `HybridWalk()` (601) and `PhaseWalk()` (703) follow `Move`; `WalkNew()` (701) follows only the remote sticks. The robot switches between them directly.
- `LieDown()` (803) lowers the robot onto its back and ends in Passive; `GetUp()` (802), from Passive, stands it up again from lying face up or face down and ends in 601.
- `ShakeHand(0)` / `ShakeHand(1)` raise and lower the hand for a handshake in PhaseWalk.

### Dances

Whole-body dances from the robot's motion library. Play one from a walking state while no other motion runs:

```python
code, motions = loco.GetMimicMotions()      # {402: {"name": "...", "duration": 19.9}, ...}
loco.PlayMimicMotion(405)                   # ends in 601
loco.StopMimicMotion()                      # stop early
```

### Arm gestures

Gestures run in PhaseWalk (703):

```python
from unitree_webrtc_sdk.h2.arm.h2_arm_action_api import action_map
from unitree_webrtc_sdk.h2.arm.h2_arm_action_client import H2ArmActionClient

loco.PhaseWalk()
arm = H2ArmActionClient()
arm.Init()
arm.ExecuteAction(action_map["clap"])       # returns when the gesture has finished
arm.ExecuteAction(action_map["nod"])
arm.ExecuteAction(action_map["hands up"])   # holds the final pose ...
arm.ExecuteAction(99)                       # ... until released (or after 20 s)
```

## Voice

```python
from unitree_webrtc_sdk.h2.audio.h2_audio_client import AudioClient

audio = AudioClient()
audio.Init()
audio.TtsMaker("Hello, I am H2.", 1)        # speaker_id 0 = Chinese, 1 = English
audio.SetVolume(60)                         # 0..100
```

Playback start and end are published on `rt/audio_msg/filter` (`{"play_state": 1 | 0}`). `GptClient.Say(text)` speaks a text in the voice assistant's voice. H2 has no audio hub and no WebRTC audio or video tracks.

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

`examples/h2/` has one script per area:

| Example | |
|---|---|
| `loco_client.py` | interactive motion menu, dances |
| `arm_action_client.py` | gestures and taught actions |
| `audio_client.py` | speech, volume, LED |
| `lowstate.py` | IMU, motor and battery state |
