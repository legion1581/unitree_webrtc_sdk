# Unitree As2

As2 Air and EDU are supported on the latest firmware. The full API reference (every api_id, request and response, error code and topic) is in this section, starting with the [As2 overview](index.md).

## Connecting

Local connections need the robot's AES-128 key (`aes_key`, 32 hex chars):

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize

conn = RobotConnection(ip="192.168.123.161", aes_key="<32 hex chars>", robot="As2").connect()
ChannelFactoryInitialize(conn)
```

## Services

| Module | Client | Service |
|---|---|---|
| `as2.sport` | `SportClient`, `SportStateMonitor` | standing, walking, gaits, body height and attitude, side gaits, handstand, biped stand, gestures |
| `as2.audio` | `AudioClient` | speech (TTS), volume, light colour, voice assistant settings, WAV playback |
| `as2.vui` | `VuiClient` | speaker volume, searchlight, LED |
| `as2.audiohub` | `AudioHubClient` | audio library, megaphone, built-in clips |
| `comm.motion_switcher` | `MotionSwitcherClient` | motion-control mode, silent boot |
| `as2.robot_state` | `RobotStateClient` | service list / switch, state report rate |
| `as2.config` | `ConfigClient` | robot key/value configuration store |
| `as2.bashrunner` | `BashRunnerClient`, `AssistantRecorderClient` | serial number, hardware version, IP addresses; note store |
| `as2.robot_type` | `RobotTypeClient` | body variant, peripheral version |
| `as2.fourg` | `FourGClient` | 4G switch |
| `as2.video` | `VideoClient` | front camera snapshot (JPEG) |
| `as2.remote_connection` | `RemoteConnectionClient` | remote (cloud) access switch |
| `as2.wireless_controller` | `WirelessController` | virtual joystick / remote buttons |
| `media` | `VideoStream`, `AudioReceiver`, `AudioPlayer` | live front camera, microphone, speaker |

## Motion

As2 stands in NORMAL_WALK (FSM 3) after boot. Every call is a transition between FSM states; `rt/sportmodestate` (`SportStateMonitor`) shows the current one.

```python
import time
from unitree_webrtc_sdk.as2.sport.sport_api import *
from unitree_webrtc_sdk.as2.sport.sport_client import SportClient
from unitree_webrtc_sdk.as2.sport.sport_state import SportStateMonitor

sport = SportClient()
sport.SetTimeout(10.0)
sport.Init()
mon = SportStateMonitor().Start(lambda fsm_id, name: print("fsm:", fsm_id, name))

t0 = time.time()
while time.time() - t0 < 2:                 # vx fwd, vy left, yaw rate (+ = left); resend at 10 Hz
    sport.Move(0.5, 0.0, 0.0)
    time.sleep(0.1)

sport.SwitchGait(AS2_GAIT_RUN)              # 4 SPORT_MODE; AS2_GAIT_CLIMB = 5 CLIMB_MODE
sport.BalanceStand()                        # back to 3 NORMAL_WALK
sport.BodyHeight(0.45); sport.BalanceStand()
sport.Euler(0.0, 0.3, 0.0); sport.BalanceStand()
sport.BipedStand(True); sport.BipedStand(False)
sport.Greeting()                            # returns when finished, back in NORMAL_WALK
sport.StandDown()                           # lie down
sport.RecoveryStand()                       # get up into NORMAL_WALK
```

- Each `Move` lasts about 1 s; send it continuously for steady walking.
- Gestures (`Greeting`, `Heart`, `Content`, `Dance1`, `Dance2`, `HandShake`, `Stretch`, `FrontJump`, `PushUp`, `UpJump`) reply when finished. Only `Damp()` interrupts them.
- A call that the current state does not allow returns `-1`.
- `SetAutoRecover(False)` keeps a fallen robot down (PASSIVE) instead of getting up by itself.

## Voice and audio

```python
from unitree_webrtc_sdk.as2.audio.audio_client import AudioClient
from unitree_webrtc_sdk.as2.vui.vui_client import VuiClient
from unitree_webrtc_sdk.media import AudioPlayer

audio = AudioClient()
audio.Init()
audio.TtsMaker("Hello, I am As2.", 1)       # speaker_id 0 = Chinese, 1 = English
audio.SetVolume(60)                         # 0..100

vui = VuiClient()
vui.Init()
vui.SetBrightness(5)                        # searchlight 0..10

player = AudioPlayer()
player.Start()
player.Play("greeting.mp3")                 # streams the file over the WebRTC audio track
```

Uploading to the robot's audio library (`AudioHubClient.UploadAudioFile` + `PlayByUUID`) plays files without the WebRTC warm-up delay. The robot microphone is available with `media.AudioReceiver`.

## Topics

| Topic | Content |
|---|---|
| `rt/lf/sportmodestate` | `mode` (FSM id), `progress`, odometry, velocity, IMU |
| `rt/lf/lowstate` | IMU and motor states |
| `rt/lf/bmsstate` | battery |
| `rt/audiohub/player/state` | audio library player |
| `rt/servicestate` | service list |

`ChannelSubscriber("rt/lowstate")` and `ChannelSubscriber("rt/sportmodestate")` work as with DDS.

## Examples

`examples/as2/` has one script per area:

| Example | |
|---|---|
| `sport_client.py` | interactive motion menu |
| `audio_client.py` | speech, volume, searchlight, LED |
| `front_camera.py` | front camera snapshot and live video |
| `lowstate.py` | IMU, motor and battery state |
