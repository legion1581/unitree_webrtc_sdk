# Video · R1

Head camera: single JPEG snapshots over RPC (`VideoClient`), and the live H.264 stream over the WebRTC video track (`VideoStream`).

| | |
|---|---|
| Service | `videohub` (`rt/api/videohub/request`) |
| Client | `unitree_webrtc_sdk.r1.video.video_client.VideoClient` |
| Async twin | `AsyncVideoClient` |
| Live stream | `unitree_webrtc_sdk.media.VideoStream`, see [Media](media.md#videostream) |

It is the same service and client as on Go2; `r1.video.video_client` re-exports the Go2 client.

## VideoClient

| Method | api_id | Parameter | Returns |
|---|---|---|---|
| `GetImageSample()` | 1001 | – | `(code, jpeg_bytes)` |

### GetImageSample()

Returns the latest camera frame as JPEG `bytes` (starting with `FF D8`). The JPEG travels in the response's raw data field, not in the JSON `data` string.

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.r1.video.video_client import VideoClient

conn = RobotConnection.from_env(robot="R1").connect()
ChannelFactoryInitialize(conn)

client = VideoClient()
client.Init()
code, jpeg = client.GetImageSample()
if code == 0:
    with open("snapshot.jpg", "wb") as f:
        f.write(jpeg)
```

The service handles only api_id 1001. Its api_id 1 (version) reply is not forwarded to WebRTC clients, so `GetServerApiVersion()` times out. Other api_ids get no reply.

`videohub` and the stereo camera streaming service (`stereo_patch_pc1`) use the same camera. If snapshots or the live stream stay empty, check with [`RobotStateClient.ServiceList()`](robot-state.md) that `video_hub` is running.

## Live video

For continuous frames, use the WebRTC video track: H.264, 1280×720, decoded on your computer.

```python
from unitree_webrtc_sdk.media import VideoStream

with VideoStream() as stream:        # switches the robot's video track on
    img = stream.Read(timeout=2)     # numpy BGR array or None
```

Full reference: [Media](media.md#videostream).
