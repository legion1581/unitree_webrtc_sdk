# Unitree Go2

Go2 Air, Pro and EDU are supported on firmware **1.1.15**. The full API reference (every api_id, request and response, error code and topic) is in the wiki: **[Go2 · firmware 1.1.15](https://github.com/legion1581/unitree_webrtc_sdk/wiki/Go2-1.1.15)**.

## Connecting

Firmware 1.1.15 needs the robot's AES-128 key (`aes_key`, 32 hex chars) for local connections:

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize

conn = RobotConnection(ip="192.168.123.161", aes_key="<32 hex chars>", robot="Go2").connect()
ChannelFactoryInitialize(conn)
```

## Services

| Module | Client | Service |
|---|---|---|
| `go2.sport` | `SportClient` | locomotion, gaits, gestures, flips, AI modes |
| `comm.motion_switcher` | `MotionSwitcherClient` | motion-control mode, silent boot, default mode |
| `go2.vui` | `VuiClient` | volume, head-light brightness, body LED colour / blink |
| `go2.audiohub` | `AudioHubClient` | audio library, upload, playback, megaphone, built-in clips |
| `go2.video` | `VideoClient` | camera snapshot (JPEG) |
| `go2.robot_state` | `RobotStateClient` | service list / switch, state report rate |
| `go2.obstacles_avoid` | `ObstaclesAvoidClient` | obstacle avoidance switch and avoid-aware moves |
| `go2.config` | `ConfigClient` | robot key/value configuration store |
| `go2.utrack` | `UtrackClient` | UWB tracking switch |
| `go2.bashrunner` | `BashRunnerClient`, `AssistantRecorderClient` | robot info scripts (serial, versions, self-test), notes |
| `go2.programming_actuator` | `ProgrammingActuatorClient` | graphical-programming hotkeys and uploads |
| `go2.fourg` | `FourGClient` | 4G module switch |
| `go2.gpt` | `GptClient` | voice assistant |
| `go2.pet` | `PetClient` | pet mode |
| `go2.remote_connection` | `RemoteConnectionClient` | remote (cloud) access switch |
| `go2.lidar` | `LidarClient` | L1 lidar on/off and decoded point clouds |
| `go2.wireless_controller` | `WirelessController` | virtual joystick / remote buttons |
| `media` | `VideoStream`, `AudioReceiver`, `AudioPlayer` | live camera, microphone, speaker |

## Motion

```python
from unitree_webrtc_sdk.go2.sport.sport_client import SportClient

sport = SportClient()
sport.SetTimeout(10.0)
sport.Init()
sport.StandUp()
sport.Hello()                               # returns when the gesture has finished
sport.Move(0.3, 0.0, 0.0)                   # velocity command, re-send at >= 20 Hz
sport.StopMove()                            # also interrupts a running gesture
```

The method names and arguments are those of `unitree_sdk2py.go2.sport.sport_client.SportClient`. The client also has the firmware's extra modes: `RecoveryStand`, `ContinuousGait`, `GetSpeedLevel`, `ForceFollow`, `RageMode` and more.

### Current motion mode

```python
from unitree_webrtc_sdk.go2.sport.sport_state import SportModeMonitor

mon = SportModeMonitor().Start(lambda mode: print("mode:", mode))
sport.FreeBound(True)                       # -> mode: FreeBound
```

## Camera, audio, lidar

```python
from unitree_webrtc_sdk.media.video import VideoStream
from unitree_webrtc_sdk.media.audio import AudioPlayer
from unitree_webrtc_sdk.go2.lidar.lidar_client import LidarClient

with VideoStream(conn) as cam:
    frame = cam.Read(timeout=5)             # numpy BGR image

AudioPlayer(conn).Play("bark.mp3")          # stream a file to the robot's speaker

lidar = LidarClient(conn)
lidar.Start(lambda msg: print(len(msg.data["positions"]) // 3, "points"))
```

## Examples

`examples/go2/` mirrors the `unitree_sdk2py` Go2 examples:

| Example | |
|---|---|
| `sport_client.py` | interactive motion menu |
| `vui_client.py` | volume, brightness, body LED |
| `audiohub_client.py` | upload and play audio |
| `front_camera.py` | live camera window |
| `lidar_stream.py` | lidar point clouds |
| `lowstate.py` | motor / IMU / battery state |
| `robot_state_client.py` | service list |
| `obstacles_avoid_client.py` | avoidance-aware moves |
| `wireless_controller.py` | drive with the virtual remote |
