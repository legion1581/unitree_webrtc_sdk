# Audio & VUI · R1

Speech (offline TTS), speaker volume, head LED, WAV playback and the voice assistant settings (mode, wake-up name, speech recognition, offline voice commands).

VUI stands for **voice user interface**. On this robot it is reached through the `voice` service, so the client is also available as `VuiClient` (async `AsyncVuiClient`): the same class under a second name.

| | |
|---|---|
| Service | `voice` (`rt/api/voice/request`) |
| Client | `unitree_webrtc_sdk.r1.audio.r1_audio_client.AudioClient` (alias `VuiClient`) |
| Async twin | `AsyncAudioClient` (alias `AsyncVuiClient`) |
| Constants | `unitree_webrtc_sdk.r1.audio.r1_audio_api` (`ROBOT_API_ID_AUDIO_*`, `TTS_SPEAKER_*`, `VUI_MODE_*`, `AUDIO_PLAY_STATE_TOPIC`, `AUDIO_ERR_FAILED`) |
| State topic | `rt/audio_msg/filter` |
| Error code | Every failure is **`100`** (bad JSON, missing key, value out of range, cannot play) |

The service does not answer api_id 1 (`GetServerApiVersion` times out) or unknown api_ids.

## API overview

| Method | api_id | Parameter JSON | Returns | Notes |
|---|---|---|---|---|
| `TtsMaker(text, speaker_id=1)` | 1001 | `{"index": int, "speaker_id": int, "text": str}` | code | Returns as soon as the text is queued |
| `PlayStop(app_name="")` | 1004 | `{"app_name": str}` | code | Stops whatever is playing |
| `GetVolume()` | 1005 | – | `(code, {"volume": int})` | |
| `SetVolume(volume)` | 1006 | `{"volume": 0..100}` | code | Persistent |
| `LedControl(R, G, B)` | 1010 | `{"R": int, "G": int, "B": int}` | code | 0..255 per channel |
| `GetVuiMode()` *(extension)* | 1007 | – | `(code, int)` (reply `{"mode": int}`) | |
| `SetVuiMode(mode)` *(extension)* | 1008 | `{"mode": 1..3}` | code | Persistent |
| `PlayWavFile(path)` *(extension)* | 1009 | `{"path": str}` | code | Mono WAV stored on the robot |
| `GetWakeupName()` *(extension)* | 1011 | – | `(code, {"cn_name": str, "en_name": str})` | |
| `SetWakeupName(cn_name=None, en_name=None)` *(extension)* | 1012 | `{"cn_name": str, "en_name": str}` (either key) | code | Persistent |
| `GetAsrEnable()` *(extension)* | 1013 | – | `(code, int)` (reply `{"enable": int}`) | |
| `SetAsrEnable(enable)` *(extension)* | 1014 | `{"enable": 0 \| 1}` | code | Until the next reboot |
| `GetOfflineVoiceEnable()` *(extension)* | 1015 | – | `(code, int)` (reply `{"enable": int}`) | |
| `SetOfflineVoiceEnable(enable)` *(extension)* | 1016 | `{"enable": 0 \| 1}` | code | Persistent |

*Extension* = extra robot function.

Not available: PlayStream (1003) needs a binary payload that the WebRTC bridge does not forward, and ASR (1002) is not served. To play a local file, use [`AudioPlayer`](audio-hub.md#audioplayer) (audio hub upload + play); `PlayWavFile` plays a WAV that is already on the robot.

## Methods

### TtsMaker(text, speaker_id=1)

Speaks `text` with the robot's offline text-to-speech.

| `speaker_id` | Constant | Voice |
|---|---|---|
| 0 | `TTS_SPEAKER_CHINESE` | Chinese |
| 1 | `TTS_SPEAKER_ENGLISH` | English (default) |

The robot replies as soon as the text is queued, before it is spoken. Watch [`rt/audio_msg/filter`](#playback-state-topic) for the end of playback. The client numbers the requests itself (`index`).

### PlayStop(app_name="")

Stops whatever is playing: speech, a WAV file or an [Audio Hub](audio-hub.md) file.

### GetVolume() / SetVolume(volume)

Speaker volume, `0` to `100`. `GetVolume()` returns a dict, `(0, {"volume": 60})`. The value is persistent. Out of range (for example 101) returns `100`.

### LedControl(R, G, B)

Sets the head LED colour, 0..255 per channel. Leave at least 200 ms between calls.

### GetVuiMode() / SetVuiMode(mode)

The voice assistant's listening mode:

| `mode` | Constant | Behaviour |
|---|---|---|
| 1 | `VUI_MODE_WAKE_WORD` | Listens for the wake-up name |
| 2 | `VUI_MODE_PUSH_TO_TALK` | Listens while L2 + Select is pressed on the remote |
| 3 | `VUI_MODE_OFF` | Voice assistant off |

The robot replies at once and applies the change about 1 s later, with a short spoken prompt. The mode is persistent.

### PlayWavFile(path)

Plays a WAV file that is already on the robot. `path` is an absolute path on the robot. The file must be **mono**; the robot resamples it. A missing or unreadable file, or a file that is not mono, returns `100`.

### GetWakeupName() / SetWakeupName(cn_name=None, en_name=None)

The wake-up names, Chinese and English. The defaults are `同学` and `robot`. Pass one name or both. Persistent.

```python
code, names = audio.GetWakeupName()      # (0, {"cn_name": "同学", "en_name": "robot"})
audio.SetWakeupName(en_name="robby")
```

### GetAsrEnable() / SetAsrEnable(enable)

Speech recognition on (`1`) or off (`0`). The setting lasts until the next reboot.

### GetOfflineVoiceEnable() / SetOfflineVoiceEnable(enable)

Offline voice commands on (`1`) or off (`0`). Persistent.

## Playback state topic

`rt/audio_msg/filter` (`AUDIO_PLAY_STATE_TOPIC`) reports when the speaker starts and stops, for every source: speech, WAV files and the Audio Hub. The payload is a JSON string:

| Message | Meaning |
|---|---|
| `{"play_state": 1}` | Sound started |
| `{"play_state": 0}` | Sound ended |

```python
import json, threading
from unitree_webrtc_sdk import ChannelSubscriber

done = threading.Event()
def on_play(msg):
    if json.loads(msg).get("play_state") == 0:
        done.set()

ChannelSubscriber("rt/audio_msg/filter").Init(on_play)
audio.TtsMaker("Hello, I am R1.")
done.wait(15)
```

## Example

```python
import time
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.r1.audio.r1_audio_api import TTS_SPEAKER_ENGLISH, VUI_MODE_PUSH_TO_TALK
from unitree_webrtc_sdk.r1.audio.r1_audio_client import AudioClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="R1").connect()
ChannelFactoryInitialize(conn)

audio = AudioClient()
audio.SetTimeout(5.0)
audio.Init()

code, vol = audio.GetVolume()             # (0, {"volume": 60})
audio.SetVolume(70)
audio.TtsMaker("Hello, I am R1.", TTS_SPEAKER_ENGLISH)

audio.LedControl(0, 128, 255)
time.sleep(0.3)
audio.LedControl(0, 0, 0)

audio.SetVuiMode(VUI_MODE_PUSH_TO_TALK)
audio.SetVolume(vol["volume"])
conn.close()
```

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| 100 | `AUDIO_ERR_FAILED` | Any failure: bad JSON, missing key, value out of range, file cannot be played |
