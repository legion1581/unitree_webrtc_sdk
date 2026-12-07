# Topics and Streams

The robot's `webrtc_bridge` forwards selected DDS topics over the WebRTC data channel. Camera video and audio travel as WebRTC media tracks. This page explains the general mechanics. The list of topics, their fields and the media details are robot-specific:

- Go2: [Topics](go2/topics.md), [Media](go2/media.md), [Lidar](go2/lidar.md), [Wireless Controller](go2/wireless-controller.md)

## ChannelSubscriber

DDS-style subscriber:

```python
ChannelSubscriber(name, type=None, connection=None, raw=False)
```

| Argument | Description |
|---|---|
| `name` | Topic name (`rt/...`). DDS names that the bridge forwards under another name are translated (see [Topic aliases](#topic-aliases)). |
| `type` | Accepted so that DDS code runs unchanged. It is ignored, because messages arrive as JSON. |
| `connection` | Robot to subscribe on. Default: the connection given to `ChannelFactoryInitialize`. |
| `raw` | `True` delivers the full transport message `{"type", "topic", "data"}` instead of only `data`. |

| Method | Description |
|---|---|
| `Init(handler=None, queueLen=0)` | Start receiving. With a `handler`, every message is passed to `handler(msg)`. Without one, messages are queued (`queueLen` items, minimum 1) for `Read`. Calling `Init` a second time does nothing. |
| `Read(timeout=None)` | Queue mode only: return the next message, or `None` on timeout. When the queue is full, the oldest message is dropped, like a DDS `KEEP_LAST` reader. |
| `Close()` | Stop receiving. The robot-side subscription is removed when the last subscriber of the topic closes. |
| `topic` | The name actually used on the bridge (property). |

Callback style:

```python
from unitree_webrtc_sdk import ChannelSubscriber

def on_low(msg):
    print(msg.imu_state.rpy, msg.bms_state.soc)

low = ChannelSubscriber("rt/lowstate")
low.Init(on_low, 10)
```

Polling style:

```python
state = ChannelSubscriber("rt/sportmodestate")
state.Init(None, 1)              # keep only the newest message
msg = state.Read(timeout=1.0)    # None if nothing arrived within 1 s
```

`ChannelSubscriber` is also a context manager that calls `Close()` on exit.

### Threading

Handlers run on the **connection's event-loop thread**. Keep them short:

- Do not call blocking client methods inside a handler. They raise `RuntimeError` there, because waiting on the loop thread would deadlock. Use the `Async*` client (`asyncio.ensure_future(client.Method())`) or move the work to another thread.
- A handler that raises is logged and skipped. Other subscribers of the same topic still receive the message.
- For slow processing, use queue mode (`Init(None, n)`) and `Read` from your own thread.

### Topic aliases

On the robot, some DDS topics are forwarded under a different name. `ChannelSubscriber` and `ChannelPublisher` translate the DDS name, so DDS code keeps working:

| DDS name | Name on the bridge |
|---|---|
| `rt/lowstate` | `rt/lf/lowstate` |
| `rt/sportmodestate` | `rt/lf/sportmodestate` |

The `lf` (low-frequency) topics are reduced-rate copies of the DDS topics, sized for the data channel. Code written for 500 Hz `rt/lowstate` must not depend on the rate. The table is `unitree_webrtc_sdk.core.channel.TOPIC_ALIASES`. `RobotConnection.subscribe` (low level) does not translate names.

## ChannelPublisher

```python
ChannelPublisher(name, type=None, connection=None)
```

| Method | Description |
|---|---|
| `Init()` | Does nothing; kept so DDS-style code runs unchanged. |
| `Write(msg, timeout=None) -> bool` | Send `msg` (dict, `Msg`, a dataclass, or a string) as JSON on the topic. Returns `True` once queued. Raises `ConnectionError` when the data channel is closed. |
| `Close()` | Does nothing. |

The bridge accepts only a few topics **from** clients, for example the virtual remote and the lidar switch. The helper classes on the robot pages (`WirelessController`, `LidarClient.SwitchSet`) use these for you.

## Messages

Messages are `Msg` objects: dicts with attribute access, recursively (see [Core API](core-api.md#msg)). Field names are those of the DDS IDL types (`imu_state`, `motor_state`, `foot_force`, ...).

Some topics carry a `std_msgs::String_` on the robot. Their payload arrives as a plain Python `str`, usually JSON text, and must be decoded:

```python
import json

def on_multiple(msg):
    state = json.loads(msg) if isinstance(msg, str) else msg
    print(state["volume"], state["speedLevel"])
```

## Media tracks

The camera image (H.264) and the robot microphone (Opus) arrive as WebRTC media tracks. Audio can also be sent to the robot speaker. The robot sends a track only after the client switches it on. The media classes do this:

| Class | Purpose |
|---|---|
| `unitree_webrtc_sdk.media.VideoStream` | Front camera frames (`av.VideoFrame` or numpy arrays) |
| `unitree_webrtc_sdk.media.AudioReceiver` | Microphone frames (`av.AudioFrame`) |
| `unitree_webrtc_sdk.media.AudioPlayer` | Play local audio files on the robot speaker |

Details and examples: [Go2 Media](go2/media.md).

## Low-level access

`RobotConnection.subscribe(topic, callback)` and `RobotConnection.publish(topic, data)` work with raw transport messages and exact bridge topic names. `RobotConnection.raw` is the underlying `unitree_webrtc_connect.UnitreeWebRTCConnection` for anything the SDK does not wrap.
