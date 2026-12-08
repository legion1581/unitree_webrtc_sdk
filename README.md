<p align="center">
  <img src="https://raw.githubusercontent.com/legion1581/unitree_webrtc_sdk/master/images/hero.png" alt="Unitree WebRTC SDK" width="100%">
</p>

<p align="center">
  <a href="https://pypi.org/project/unitree-webrtc-sdk/"><img src="https://img.shields.io/pypi/v/unitree-webrtc-sdk?label=PyPI&color=0e9fb8" alt="PyPI version"></a>
  <a href="https://pypi.org/project/unitree-webrtc-sdk/"><img src="https://img.shields.io/badge/python-3.10%2B-0e9fb8" alt="Python 3.10+"></a>
  <a href="https://github.com/legion1581/unitree_webrtc_sdk/blob/master/LICENSE"><img src="https://img.shields.io/github/license/legion1581/unitree_webrtc_sdk?color=0e9fb8" alt="License"></a>
  <a href="https://legion1581.github.io/unitree_webrtc_sdk/"><img src="https://img.shields.io/badge/docs-site-0e9fb8" alt="Documentation"></a>
</p>

<p align="center">
  <a href="https://legion1581.github.io/unitree_webrtc_sdk/go2/"><img src="https://img.shields.io/badge/Go2-supported-2ea44f" alt="Go2 supported"></a>
  <a href="https://legion1581.github.io/unitree_webrtc_sdk/as2/"><img src="https://img.shields.io/badge/As2-supported-2ea44f" alt="As2 supported"></a>
  <a href="https://legion1581.github.io/unitree_webrtc_sdk/r1/"><img src="https://img.shields.io/badge/R1-supported-2ea44f" alt="R1 supported"></a>
  <a href="https://legion1581.github.io/unitree_webrtc_sdk/g1/"><img src="https://img.shields.io/badge/G1-supported-2ea44f" alt="G1 supported"></a>
  <a href="https://legion1581.github.io/unitree_webrtc_sdk/h2/"><img src="https://img.shields.io/badge/H2-supported-2ea44f" alt="H2 supported"></a>
</p>

# Unitree WebRTC SDK

Control Unitree robots from Python over **WebRTC**, with a familiar DDS-style client API.

Every Unitree robot runs a `webrtc_bridge`, the channel the Unitree app uses. It carries the same RPC requests and topics as DDS. This SDK exposes them as Python service clients and DDS-style channels, so existing DDS client code ports by changing the imports and the `ChannelFactoryInitialize` line. It works over the robot's Wi-Fi AP, your LAN, or remotely through Unitree's servers. You need no Ethernet cable, jailbreak or firmware change.

- **High-level services**: every RPC service the robot serves over WebRTC, as typed Python clients.
- **Topics and streams**: `ChannelSubscriber` / `ChannelPublisher`, plus the live camera, microphone and speaker.
- **Blocking or asyncio**: every client exists as a blocking class (`XxxClient`) and an async twin (`AsyncXxxClient`).
- **Multi-robot**: one `RobotConnection` per robot. Run as many robots, of any model, as you like in one process.
- Built on [`unitree_webrtc_connect`](https://pypi.org/project/unitree_webrtc_connect/) as the transport.

## Supported robots

| Robot | Status | Guide | API reference |
|---|---|---|---|
| Go2 (Air / Pro / EDU) | supported | [Go2 guide](https://legion1581.github.io/unitree_webrtc_sdk/go2/guide/) | [Go2 services](https://legion1581.github.io/unitree_webrtc_sdk/go2/) |
| As2 (Air / Pro / EDU) | supported | [As2 guide](https://legion1581.github.io/unitree_webrtc_sdk/as2/guide/) | [As2 services](https://legion1581.github.io/unitree_webrtc_sdk/as2/) |
| R1 (Air / Pro / EDU) | supported | [R1 guide](https://legion1581.github.io/unitree_webrtc_sdk/r1/guide/) | [R1 services](https://legion1581.github.io/unitree_webrtc_sdk/r1/) |
| G1 (Air / EDU) | supported | [G1 guide](https://legion1581.github.io/unitree_webrtc_sdk/g1/guide/) | [G1 services](https://legion1581.github.io/unitree_webrtc_sdk/g1/) |
| H2 | supported | [H2 guide](https://legion1581.github.io/unitree_webrtc_sdk/h2/guide/) | [H2 services](https://legion1581.github.io/unitree_webrtc_sdk/h2/) |

The **[documentation site](https://legion1581.github.io/unitree_webrtc_sdk/)** documents every service, api_id, topic and error code, one section per robot, with 3D animations of the motion APIs. The SDK targets the latest firmware of each robot.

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
from unitree_webrtc_sdk.comm.motion_switcher.motion_switcher_client import MotionSwitcherClient

conn = RobotConnection(ip="192.168.123.161", aes_key="<32 hex chars>", robot="Go2").connect()
ChannelFactoryInitialize(conn)              # DDS: ChannelFactoryInitialize(0, "eth0")

msc = MotionSwitcherClient()
msc.SetTimeout(5.0)
msc.Init()
print(msc.CheckMode())                      # (0, {'name': 'mcf', 'form': '0'})
conn.close()
```

After the connection, the clients work like their DDS counterparts. Each robot's clients live under `unitree_webrtc_sdk.<robot>` (for example `unitree_webrtc_sdk.go2.sport.sport_client.SportClient`). Clients shared by all robots live under `unitree_webrtc_sdk.comm`.

## Connecting

```python
RobotConnection(method="ap", aes_key="...")                            # robot's Wi-Fi AP
RobotConnection(ip="192.168.123.161", aes_key="...")                   # same LAN, by IP
RobotConnection(serial_number="B42D2000XXXXXXXX", aes_key="...")       # same LAN, found by serial
RobotConnection(serial_number="B42D2000XXXXXXXX", method="remote",
                username="you@example.com", password="...")            # from anywhere
RobotConnection.from_env()                                             # UNITREE_ROBOT_IP, UNITREE_AES_KEY, ...
```

| Argument | |
|---|---|
| `robot` | `"Go2"`, `"As2"`, `"R1"`, `"G1"` or `"H2"` (default `"Go2"`) |
| `aes_key` | the robot's AES-128 key, 32 hex chars, required for local connections |
| `method` | `"sta"` (default, same network), `"ap"` (robot's Wi-Fi AP) or `"remote"` (through Unitree's servers) |
| `request_timeout` | default RPC timeout in seconds; `client.SetTimeout()` overrides it per client |

A connection is a context manager (`with RobotConnection(...) as conn:`), and `async with` works for asyncio code. `from_env()` reads `UNITREE_ROBOT_IP`, `UNITREE_SERIAL_NUMBER`, `UNITREE_CONNECTION_METHOD`, `UNITREE_AES_KEY`, `UNITREE_USERNAME`, `UNITREE_PASSWORD`, `UNITREE_REGION` and `UNITREE_ROBOT`.

## Topics

```python
from unitree_webrtc_sdk import ChannelSubscriber

def on_state(msg):                          # fields work like the IDL types: msg.imu_state.rpy
    print(msg.imu_state.rpy)

sub = ChannelSubscriber("rt/lowstate")
sub.Init(on_state)                          # or sub.Init() and poll sub.Read(timeout)
```

The DDS topic names resolve to the robot's WebRTC topics automatically. For example, `rt/lowstate` becomes `rt/lf/lowstate`.

## asyncio

```python
import asyncio
from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.comm.motion_switcher.motion_switcher_client import AsyncMotionSwitcherClient

async def main():
    async with RobotConnection(ip="192.168.123.161", aes_key="...") as conn:
        msc = AsyncMotionSwitcherClient(conn)
        msc.Init()
        print(await msc.CheckMode())

asyncio.run(main())
```

## Multiple robots

```python
dog = RobotConnection(ip="192.168.123.161", aes_key="...", robot="Go2", name="dog").connect()
humanoid = RobotConnection(ip="192.168.123.164", aes_key="...", robot="R1", name="humanoid").connect()

dog_modes = MotionSwitcherClient(dog);           dog_modes.Init()
humanoid_modes = MotionSwitcherClient(humanoid); humanoid_modes.Init()
print(dog_modes.CheckMode(), humanoid_modes.CheckMode())
```

Pass `connection=` to any client, subscriber or stream. `ChannelFactoryInitialize` only sets the default robot.

## Raw calls and errors

Every client has `CallApi(api_id, parameter)` for any api_id of its service. Call `rpc_error_description(code)` to get the meaning of a return code. Robot fault reports arrive through `conn.on_error(callback)`.

## Examples

Every example reads the robot from the environment:

```sh
export UNITREE_ROBOT_IP=192.168.123.161   # or UNITREE_SERIAL_NUMBER
export UNITREE_AES_KEY=<32 hex chars>
python examples/common/async_client.py
```

| Folder | |
|---|---|
| `examples/common/` | asyncio usage, multiple robots in one script, robot fault reports |
| `examples/go2/` | Go2 services and streams; see the [Go2 guide](https://legion1581.github.io/unitree_webrtc_sdk/go2/guide/) |
| `examples/as2/` | As2 sport modes, gaits and gestures, audio and the front camera; see the [As2 guide](https://legion1581.github.io/unitree_webrtc_sdk/as2/guide/) |
| `examples/r1/` | R1 motion, gestures, audio and state; see the [R1 guide](https://legion1581.github.io/unitree_webrtc_sdk/r1/guide/) |
| `examples/g1/` | G1 motion and mimic motions, gestures, audio and state; see the [G1 guide](https://legion1581.github.io/unitree_webrtc_sdk/g1/guide/) |
| `examples/h2/` | H2 motion and dances, gestures, audio and state; see the [H2 guide](https://legion1581.github.io/unitree_webrtc_sdk/h2/guide/) |

## Community

Join the [RoboLegion](https://robolegion.com) community for news, guides and support.

## Support

If you like this project, please consider buying me a coffee:

<a href="https://www.buymeacoffee.com/legion1581" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" style="height: 60px !important;width: 217px !important;" ></a>
