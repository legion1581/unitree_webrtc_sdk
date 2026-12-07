# Media · Go2

Live camera video, the robot microphone, and audio playback on the robot speaker, all over WebRTC media tracks.

| Class | Module | Direction | Format |
|---|---|---|---|
| `VideoStream` | `unitree_webrtc_sdk.media` | robot → you | Front camera, H.264 1280×720, decoded to `av.VideoFrame` |
| `AudioReceiver` | `unitree_webrtc_sdk.media` | robot → you | Microphone, `av.AudioFrame`, 48 kHz stereo s16 |
| `AudioPlayer` | `unitree_webrtc_sdk.media` | you → robot | Local audio files played on the robot speaker |

All three take `connection=None` (the default connection) as their first argument. Decoding uses `aiortc` / PyAV, which the transport installs.

The robot sends video and audio only after the client switches the corresponding channel on. `VideoStream.Start()` and `AudioReceiver.Start()` do this, and `Stop()` switches it off again.

## VideoStream

```python
VideoStream(connection=None, queue_len=1)
```

| Method | Description |
|---|---|
| `Start(callback=None)` | Switch the video channel on. With `callback`, every `av.VideoFrame` goes to `callback(frame)` on the connection's loop thread. Without one, frames are queued for `Read` (newest kept). |
| `Read(timeout=None, format="bgr24")` | Latest frame as a numpy array (`format` as in `av.VideoFrame.to_ndarray`), or `None` on timeout. Needs numpy. |
| `ReadFrame(timeout=None)` | Latest `av.VideoFrame`, or `None`. |
| `frames()` | Async iterator of `av.VideoFrame`. It polls the queue without blocking the loop. |
| `Stop()` | Switch the video channel off and stop delivering. |
| `with VideoStream() as vs:` | `Start()` on enter, `Stop()` on exit. |

Polling (OpenCV window):

```python
import cv2
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.media import VideoStream

conn = RobotConnection.from_env().connect()
ChannelFactoryInitialize(conn)

with VideoStream() as stream:
    while True:
        img = stream.Read(timeout=2)            # BGR numpy array, 1280x720
        if img is None:
            continue
        cv2.imshow("go2", img)
        if cv2.waitKey(1) & 0xFF == 27:         # Esc
            break
cv2.destroyAllWindows()
conn.close()
```

Callback:

```python
vs = VideoStream(conn)
vs.Start(lambda frame: print(frame.width, frame.height, frame.pts))
```

asyncio:

```python
vs = VideoStream(conn); vs.Start()
async for frame in vs.frames():
    img = frame.to_ndarray(format="bgr24")
```

For single full-resolution stills, use `VideoClient.GetImageSample()` ([Video](video.md)).

## AudioReceiver

```python
AudioReceiver(connection=None)
```

| Method | Description |
|---|---|
| `Start(callback)` | Switch the audio channel on. Every microphone frame (`av.AudioFrame`, 48 kHz, stereo, signed 16-bit) goes to `callback(frame)` on the connection's loop thread. |
| `Stop()` | Switch the audio channel off. |

Record five seconds to a WAV file:

```python
import time, wave
from unitree_webrtc_sdk.media import AudioReceiver

chunks = []
mic = AudioReceiver(conn)
mic.Start(lambda f: chunks.append(f.to_ndarray().tobytes()))
time.sleep(5)
mic.Stop()

with wave.open("mic.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000)
    w.writeframes(b"".join(chunks))
```

## AudioPlayer

```python
AudioPlayer(connection=None, warmup=9.0)
```

Plays local audio files (any format PyAV reads, for example wav or mp3) on the robot speaker through an outgoing WebRTC audio track. Files play back to back on one connection.

| Method | Description |
|---|---|
| `Start()` | Attach the outgoing track. Called automatically by `Play`. |
| `Play(path)` | Queue `path` and block until all of it has been sent. |
| `await play_async(path)` | Same, as a coroutine. |
| `Clear()` | Drop queued audio. |

!!! note "Lead-in"

    When a WebRTC audio stream starts after a period of silence, the robot discards roughly the first seconds of it, up to about 8 s. `AudioPlayer` therefore sends `warmup` seconds (default 9) of silence before the first file, and keeps the track running with silence between files. As a result:

- the first `Play` on a connection starts about `warmup` seconds late, and later ones start at once;
- keep the same `AudioPlayer` and connection for several files;
- lowering `warmup` can cut off the start of the first file.

For one-shot clips without the warm-up delay, upload the file with [`AudioHubClient.UploadAudioFile`](audio-hub.md#uploadaudiofileaudio-namenone-progressnone) and play it by UUID.

```python
from unitree_webrtc_sdk.media import AudioPlayer

player = AudioPlayer(conn)
player.Play("bark.wav")         # ~9 s warm-up, then the file
player.Play("song.mp3")         # plays immediately
```

## Low-level access

`RobotConnection.add_frame_listener("video" | "audio", cb)`, `set_media_channel(kind, on)` and `add_track(track)` are the primitives behind these classes. See [Core API](../core-api.md#media-low-level).
