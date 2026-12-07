# Video · Go2

Front camera: single full-HD JPEG snapshots over RPC (`VideoClient`), and the live H.264 stream over the WebRTC video track (`VideoStream`).

| | |
|---|---|
| Service | `videohub` (`rt/api/videohub/request`) |
| Client | `unitree_webrtc_sdk.go2.video.video_client.VideoClient` |
| Async twin | `AsyncVideoClient` |
| Live stream | `unitree_webrtc_sdk.media.VideoStream`, see [Media](media.md#videostream) |

## VideoClient

| Method | api_id | Parameter | Returns |
|---|---|---|---|
| `GetImageSample()` | 1001 | – | `(code, jpeg_bytes)` |

### GetImageSample()

Returns the latest camera frame as a **1920×1080 JPEG** (`bytes`, starting with `FF D8`). The JPEG travels in the response's raw data field, not in the JSON `data` string.

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.go2.video.video_client import VideoClient

conn = RobotConnection.from_env().connect()
ChannelFactoryInitialize(conn)

client = VideoClient()
client.Init()
code, jpeg = client.GetImageSample()
if code == 0:
    with open("snapshot.jpg", "wb") as f:
        f.write(jpeg)
```

Decode it with OpenCV if needed:

```python
import cv2, numpy as np
img = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
```

The service handles only api_id 1001. Its api_id 1 (version) reply is not forwarded to WebRTC clients, so `GetServerApiVersion()` times out. Other api_ids get no reply.

## Live video

For continuous frames, use the WebRTC video track: 1280×720 H.264, decoded on your computer.

```python
from unitree_webrtc_sdk.media import VideoStream

with VideoStream() as stream:        # switches the robot's video track on
    img = stream.Read(timeout=2)     # numpy BGR array or None
```

Full reference: [Media](media.md#videostream).

| | `GetImageSample` | `VideoStream` |
|---|---|---|
| Resolution | 1920×1080 | 1280×720 |
| Format | JPEG bytes | `av.VideoFrame` / numpy array |
| Use | occasional stills | live view, vision pipelines |
| Extra dependencies | none | `numpy` for `Read()` |
