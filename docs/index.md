---
hide:
  - navigation
---

<div class="hero" markdown>
![Unitree WebRTC SDK](assets/hero.png)
</div>

# unitree_webrtc_sdk

`unitree_webrtc_sdk` is a Python SDK for Unitree robots that talks to the robot over **WebRTC** instead of DDS.

It offers DDS-style service clients and channels. A request is the same `Request_` JSON a DDS client sends. The SDK carries it over the robot's `webrtc_bridge` data channel and uses the pip package [`unitree_webrtc_connect`](https://github.com/legion1581/unitree_webrtc_connect) as transport.

You can therefore use the SDK API from any machine that can reach the robot: over the robot's Wi-Fi hotspot, over your LAN, or over the Internet through Unitree's cloud relay. No Ethernet cable, DDS domain or network-interface setup is needed.

<div class="grid cards" markdown>

-   :material-rocket-launch:{ .lg .middle } __Getting Started__

    ---

    Install, connect over the hotspot, LAN or cloud, and make the first call.

    [:octicons-arrow-right-24: Getting Started](getting-started.md)

-   :material-swap-horizontal:{ .lg .middle } __Porting from DDS__

    ---

    The same client and channel names: in most programs only the imports change.

    [:octicons-arrow-right-24: Porting from DDS](porting-from-dds.md)

-   :material-dog-side:{ .lg .middle } __Go2__

    ---

    Sport, VUI, audio hub, lidar, camera, UWB, GPT and every other service.

    [:octicons-arrow-right-24: Go2 reference](go2/index.md)

-   :material-dog:{ .lg .middle } __As2__

    ---

    Sport modes and walking, gaits, gestures and dances, voice, audio hub, camera.

    [:octicons-arrow-right-24: As2 reference](as2/index.md)

-   :material-robot:{ .lg .middle } __R1__

    ---

    Loco states and walking, arm gestures, voice, audio player, GPT.

    [:octicons-arrow-right-24: R1 reference](r1/index.md)

-   :material-robot-outline:{ .lg .middle } __G1__

    ---

    FSM states and walking, mimic motions, arm gestures, voice, audio player, camera, GPT.

    [:octicons-arrow-right-24: G1 reference](g1/index.md)

-   :material-robot-industrial:{ .lg .middle } __H2__

    ---

    FSM states, three walking controllers, dances, arm gestures, voice, GPT.

    [:octicons-arrow-right-24: H2 reference](h2/index.md)

</div>

| | |
|---|---|
| Implemented robots | **Go2**, **As2**, **R1**, **G1**, **H2** |
| Python | 3.10 or newer |
| Transport | `unitree_webrtc_connect >= 2.3.0` |

## Install

```sh
pip install unitree-webrtc-sdk
```

Optional extras:

| Extra | Installs | Needed for |
|---|---|---|
| `audio` | `pydub` (also needs `ffmpeg` on the system) | Uploading mp3/ogg/... with `AudioHubClient`. WAV files work without it. |
| `video` | `opencv-python` | The live-view example. `VideoStream` itself does not need OpenCV. |

```sh
pip install "unitree-webrtc-sdk[audio,video]"
```

## Thirty-second example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.go2.vui.vui_client import VuiClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>").connect()
ChannelFactoryInitialize(conn)          # DDS: ChannelFactoryInitialize(0, "eth0")

vui = VuiClient()
vui.Init()
print(vui.GetVolume())                  # (0, 5)
conn.close()
```

## Robots

The SDK targets the latest firmware of every robot.

| Robot | Status | Docs |
|---|---|---|
| Go2 (Air / Pro / EDU) | supported | [Go2](go2/index.md) |
| As2 (Air / Pro / EDU) | supported | [As2](as2/index.md) |
| R1 (Air / Pro / EDU) | supported | [R1](r1/index.md) |
| G1 (Air / EDU) | supported | [G1](g1/index.md) |
| H2 | supported | [H2](h2/index.md) |

## General pages

These pages apply to every robot.

- [Getting Started](getting-started.md): connection methods, `RobotConnection`, the AES key, blocking and async clients, logging.
- [Core API](core-api.md): reference for `RobotConnection`, the common client methods, `Msg`, errors and logging.
- [Topics and Streams](topics-and-streams.md): `ChannelSubscriber` / `ChannelPublisher`, message objects, threading rules.
- [Porting from DDS](porting-from-dds.md): side-by-side DDS and WebRTC code, and what is not available.
- [Multi-Robot](multi-robot.md): several robots from one program, async concurrency.

## Return-value convention

Every request method returns the RPC status code (`0` = success), and every getter returns `(code, value)`. A non-zero code is either a transport/client error (`31xx`), a server error (`32xx`) or a service-specific code. `rpc_error_description(code)` turns any of them into text. See each robot's *Error Codes* page, for example [Go2 Error Codes](go2/error-codes.md).
