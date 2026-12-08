# Media · As2

Live camera video and two-way audio over the WebRTC tracks. The classes are the same as on Go2; the full reference is on [Go2 Media](../go2/media.md).

| Class | Module | Direction | On As2 |
|---|---|---|---|
| `VideoStream` | `unitree_webrtc_sdk.media` | robot → you | Front camera, H.264 1280×720 at 15 fps |
| `AudioReceiver` | `unitree_webrtc_sdk.media` | robot → you | Robot microphone, 48 kHz stereo frames |
| `AudioPlayer` | `unitree_webrtc_sdk.media` | you → robot | Local files on the robot speaker |

All three take `connection=None` (the default connection) as their first argument. Decoding uses `aiortc` / PyAV, which the transport installs; `VideoStream.Read()` also needs numpy.

## VideoStream

```python
import cv2
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.media import VideoStream

conn = RobotConnection.from_env(robot="As2").connect()
ChannelFactoryInitialize(conn)

with VideoStream() as stream:
    while True:
        img = stream.Read(timeout=2)            # BGR numpy array, 1280x720
        if img is None:
            continue
        cv2.imshow("as2", img)
        if cv2.waitKey(1) & 0xFF == 27:         # Esc
            break
cv2.destroyAllWindows()
conn.close()
```

The robot sends video only after `Start()` (or entering the `with` block) switches the video channel on. The first packets can arrive before a key frame; the decoder then logs a warning or two, which is harmless. For single snapshots, use `VideoClient.GetImageSample()` ([Video](video.md)).

## AudioReceiver

Receives what the robot's microphone hears, as `av.AudioFrame` objects (48 kHz, stereo, 16-bit):

```python
from unitree_webrtc_sdk.media import AudioReceiver

frames = []
mic = AudioReceiver()
mic.Start(frames.append)       # callback per frame (about 50 per second)
...
mic.Stop()
```

## AudioPlayer

Plays local files (wav, mp3, ...) on the robot speaker through the WebRTC audio track:

```python
from unitree_webrtc_sdk.media import AudioPlayer

player = AudioPlayer()         # warmup=9.0
player.Start()
player.Play("greeting.mp3")    # returns when all of it was sent
```

As on Go2, the robot drops roughly the first seconds of an audio stream that starts after silence, so `AudioPlayer` sends `warmup` seconds of silence before the first file: the first `Play` on a connection starts about 9 s late, later ones at once. See [Go2 Media](../go2/media.md#audioplayer). To play a file without the delay, upload it to the [Audio Hub](audio-hub.md).

## Low-level access

`RobotConnection.add_frame_listener("video" | "audio", cb)` and `set_media_channel(...)` are the primitives behind these classes. See [Core API](../core-api.md#media-low-level).
