# Media · G1

Live camera video over the WebRTC video track.

| Class | Module | Direction | On G1 |
|---|---|---|---|
| `VideoStream` | `unitree_webrtc_sdk.media` | robot → you | Head camera, H.264 1280×720 at 15 fps, decoded to `av.VideoFrame` |
| `AudioReceiver` | `unitree_webrtc_sdk.media` | robot → you | not available on G1 |
| `AudioPlayer` | `unitree_webrtc_sdk.media` | you → robot | not available on G1; use the G1 `AudioPlayer` below |

G1 has no WebRTC audio: the connection offers an audio track, but the robot sends no microphone frames on it and does not play audio you send to it. Sound on G1 goes through its own services, at better quality than a live stream:

| To play | Use |
|---|---|
| A local file (wav, mp3, ...) | [`g1.audiohub.audio_player.AudioPlayer`](audio-hub.md#audioplayer): `AudioPlayer().Play("file.mp3")` |
| Text | [`AudioClient.TtsMaker`](audio.md) |

## VideoStream

```python
VideoStream(connection=None, queue_len=1)
```

The class is the same as on Go2; see [Go2 Media](../go2/media.md#videostream) for the full method table (`Start`, `Read`, `ReadFrame`, `frames()`, `Stop`, context manager). The robot sends video only after `Start()` switches the video channel on; `Stop()` switches it off. Decoding uses `aiortc` / PyAV, which the transport installs; `Read()` also needs numpy.

The first packets after `Start()` can arrive before a key frame; the decoder then logs a warning or two until the next key frame, which is harmless.

```python
import cv2
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.media import VideoStream

conn = RobotConnection.from_env(robot="G1").connect()
ChannelFactoryInitialize(conn)

with VideoStream() as stream:
    while True:
        img = stream.Read(timeout=2)            # BGR numpy array, 1280x720
        if img is None:
            continue
        cv2.imshow("g1", img)
        if cv2.waitKey(1) & 0xFF == 27:         # Esc
            break
cv2.destroyAllWindows()
conn.close()
```

For single snapshots, use `VideoClient.GetImageSample()` ([Video](video.md)).

## Low-level access

`RobotConnection.add_frame_listener("video", cb)` and `set_media_channel("video", on)` are the primitives behind `VideoStream`. See [Core API](../core-api.md#media-low-level).
