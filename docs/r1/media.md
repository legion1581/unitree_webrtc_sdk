# Media · R1

Live camera video over the WebRTC video track.

| Class | Module | Direction | On R1 |
|---|---|---|---|
| `VideoStream` | `unitree_webrtc_sdk.media` | robot → you | Head camera, H.264 1280×720, decoded to `av.VideoFrame` |
| `AudioReceiver` | `unitree_webrtc_sdk.media` | robot → you | not available on R1 |
| `AudioPlayer` | `unitree_webrtc_sdk.media` | you → robot | not available on R1; use the R1 `AudioPlayer` below |

R1 has no WebRTC audio tracks: `media.AudioReceiver` receives no frames and audio sent with `media.AudioPlayer` is not played. Sound on R1 goes through its own services, at better quality than a live stream:

| To play | Use |
|---|---|
| A local file (wav, mp3, ...) | [`r1.audiohub.audio_player.AudioPlayer`](audio-hub.md#audioplayer): `AudioPlayer().Play("file.mp3")` |
| Text | [`AudioClient.TtsMaker`](audio.md) |
| A WAV already on the robot | [`AudioClient.PlayWavFile`](audio.md) |

## VideoStream

```python
VideoStream(connection=None, queue_len=1)
```

The class is the same as on Go2; see [Go2 Media](../go2/media.md#videostream) for the full method table (`Start`, `Read`, `ReadFrame`, `frames()`, `Stop`, context manager). The robot sends video only after `Start()` switches the video channel on; `Stop()` switches it off. Decoding uses `aiortc` / PyAV, which the transport installs; `Read()` also needs numpy.

```python
import cv2
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.media import VideoStream

conn = RobotConnection.from_env(robot="R1").connect()
ChannelFactoryInitialize(conn)

with VideoStream() as stream:
    while True:
        img = stream.Read(timeout=2)            # BGR numpy array, 1280x720
        if img is None:
            continue
        cv2.imshow("r1", img)
        if cv2.waitKey(1) & 0xFF == 27:         # Esc
            break
cv2.destroyAllWindows()
conn.close()
```

For single snapshots, use `VideoClient.GetImageSample()` ([Video](video.md)).

## Low-level access

`RobotConnection.add_frame_listener("video", cb)` and `set_media_channel("video", on)` are the primitives behind `VideoStream`. See [Core API](../core-api.md#media-low-level).
