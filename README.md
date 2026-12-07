<p align="center">
  <img src="https://raw.githubusercontent.com/legion1581/unitree_webrtc_sdk/master/images/hero.png" alt="Unitree WebRTC SDK" width="100%">
</p>

# Unitree WebRTC SDK

Control Unitree robots over **WebRTC** with the **same Python API as the official DDS SDK** (`unitree_sdk2py`).

The robot's `webrtc_bridge` (the channel the Unitree app uses) carries the same RPC requests and topics as DDS. This SDK exposes them through `unitree_sdk2py` class names, method names, arguments and return values. Porting DDS code means changing the imports and the `ChannelFactoryInitialize` line. It works over the robot's Wi-Fi AP, your LAN, or remotely through Unitree's servers, with no Ethernet cable, jailbreak or firmware changes.

- **Every high-level service** the robot serves over WebRTC: sport, motion switcher, VUI (incl. body LED), audio hub, video, robot state, obstacle avoidance, config, UWB tracking, bash runner, 4G, GPT, pet and more, plus extra API ids not in `unitree_sdk2py`.
- **Topics and streams**: `ChannelSubscriber` / `ChannelPublisher` for `rt/lowstate`, `rt/sportmodestate`, the wireless controller, lidar point clouds, the live camera, microphone and speaker.
- **Blocking or asyncio**: every client exists as a blocking class (`SportClient`) and an async twin (`AsyncSportClient`).
- **Multi-robot**: one `RobotConnection` per robot, as many robots as you like in one process.
- Built on [`unitree_webrtc_connect`](https://pypi.org/project/unitree_webrtc_connect/) as the transport.

## Supported robots

| Robot | Firmware | Status |
|---|---|---|
| Go2 (Air / Pro / EDU) | 1.1.15 | supported |
| G1 | – | planned |
| R1 | – | planned |
| H2 | – | planned |
| As2 | – | planned |

The full per-firmware API reference is in the **[Wiki](https://github.com/legion1581/unitree_webrtc_sdk/wiki)**.

## Installation

```sh
pip install unitree-webrtc-sdk
# optional: MP3/OGG upload to the speaker (needs ffmpeg), OpenCV live view
pip install "unitree-webrtc-sdk[audio,video]"
```

Requires Python 3.10+.

## Quick start

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.go2.sport.sport_client import SportClient

conn = RobotConnection(ip="192.168.123.161", aes_key="<32 hex chars>").connect()
ChannelFactoryInitialize(conn)              # DDS: ChannelFactoryInitialize(0, "eth0")

sport = SportClient()
sport.SetTimeout(10.0)
sport.Init()
sport.StandUp()
sport.Hello()                               # returns when the gesture has finished
sport.Move(0.3, 0.0, 0.0)                   # velocity command, re-send at >= 20 Hz
sport.StopMove()
conn.close()
```

Everything after the connection is plain `unitree_sdk2py` code.

### Connecting

```python
RobotConnection(ip="192.168.12.1", aes_key="...")                      # robot's Wi-Fi AP
RobotConnection(ip="192.168.123.161", aes_key="...")                   # same LAN, by IP
RobotConnection(serial_number="B42D2000XXXXXXXX", aes_key="...")       # same LAN, found by serial
RobotConnection(serial_number="B42D2000XXXXXXXX", method="remote",
                username="you@example.com", password="...")            # from anywhere
RobotConnection.from_env()                                             # UNITREE_ROBOT_IP, UNITREE_AES_KEY, ...
```

Go2 firmware 1.1.15 needs the robot's AES-128 key (`aes_key`, 32 hex chars) for local connections. A connection is also a context manager (`with RobotConnection(...) as conn:`), and `async with` works for asyncio code.

### Topics

```python
from unitree_webrtc_sdk import ChannelSubscriber

def on_state(msg):                          # msg fields work like the IDL types: msg.imu_state.rpy
    print(msg.body_height, msg.velocity)

sub = ChannelSubscriber("rt/sportmodestate")
sub.Init(on_state)                          # or sub.Init() and poll sub.Read(timeout)
```

`rt/lowstate` and `rt/sportmodestate` resolve to the robot's low-frequency WebRTC topics automatically.

### Current motion mode

```python
from unitree_webrtc_sdk.go2.sport.sport_state import SportModeMonitor

mon = SportModeMonitor().Start(lambda mode: print("mode:", mode))
sport.FreeBound(True)                       # -> mode: FreeBound
```

### asyncio

```python
import asyncio
from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.go2.vui.vui_client import AsyncVuiClient

async def main():
    async with RobotConnection(ip="192.168.123.161", aes_key="...") as conn:
        vui = AsyncVuiClient(conn)
        vui.Init()
        print(await vui.GetVolume())
        await vui.SetLed("cyan", time=3, flash_cycle=500)

asyncio.run(main())
```

### Multiple robots

```python
dog_a = RobotConnection(ip="192.168.123.161", aes_key="...", name="alpha").connect()
dog_b = RobotConnection(ip="192.168.123.162", aes_key="...", name="bravo").connect()

sport_a = SportClient(dog_a); sport_a.Init()
sport_b = SportClient(dog_b); sport_b.Init()
sport_a.Hello(); sport_b.Stretch()
```

Pass `connection=` to any client, subscriber or stream. `ChannelFactoryInitialize` only sets the default robot.

### Camera, audio, lidar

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

## Services (Go2, firmware 1.1.15)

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
| `go2.bashrunner` | `BashRunnerClient`, `AssistantRecorderClient` | whitelisted robot scripts (serial, versions, self-test), notes |
| `go2.programming_actuator` | `ProgrammingActuatorClient` | graphical-programming hotkeys and uploads |
| `go2.fourg` | `FourGClient` | 4G module switch |
| `go2.gpt` | `GptClient` | voice assistant |
| `go2.pet` | `PetClient` | pet mode |
| `go2.remote_connection` | `RemoteConnectionClient` | remote (cloud) access switch |
| `go2.lidar` | `LidarClient` | L1 lidar on/off and decoded point clouds |
| `go2.wireless_controller` | `WirelessController` | virtual joystick / remote buttons |
| `media` | `VideoStream`, `AudioReceiver`, `AudioPlayer` | live camera, microphone, speaker |

Every client also has `CallApi(api_id, parameter)` for raw calls. RPC return codes and their meaning are available through `rpc_error_description(code)`.

## Examples

`examples/` mirrors the `unitree_sdk2py` examples. Every script reads the robot from the environment:

```sh
export UNITREE_ROBOT_IP=192.168.123.161   # or UNITREE_SERIAL_NUMBER
export UNITREE_AES_KEY=<32 hex chars>
python examples/go2/sport_client.py
```

| Example | |
|---|---|
| `go2/sport_client.py` | interactive motion menu |
| `go2/vui_client.py` | volume, brightness, body LED |
| `go2/audiohub_client.py` | upload and play audio |
| `go2/front_camera.py` | live camera window |
| `go2/lidar_stream.py` | lidar point clouds |
| `go2/lowstate.py` | motor / IMU / battery state |
| `go2/robot_state_client.py` | service list |
| `go2/obstacles_avoid_client.py` | avoidance-aware moves |
| `go2/wireless_controller.py` | drive with the virtual remote |
| `common/async_client.py` | asyncio usage |
| `common/multi_robot.py` | two robots in one script |
| `common/robot_errors.py` | robot fault reports |

## Thanks

A big thank you to the [RoboLegion](https://robolegion.com) community.

Thanks to the [tfoldi WebRTC project](https://github.com/tfoldi/go2-webrtc), [abizovnuralem](https://github.com/abizovnuralem) for the original LiDAR support and [MrRobotoW](https://github.com/MrRobotoW) for the LiDAR plot example.

## Support

If you like this project, please consider buying me a coffee:

<a href="https://www.buymeacoffee.com/legion1581" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" style="height: 60px !important;width: 217px !important;" ></a>
