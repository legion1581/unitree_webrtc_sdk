# Audio · As2

Speech (offline TTS), speaker volume, light colour, WAV playback and the voice assistant settings (mode, wake-up name, speech recognition, offline voice commands). Same service and client as on R1 and G1; the method details are on [G1 Audio](../g1/audio.md).

| | |
|---|---|
| Service | `voice` (`rt/api/voice/request`) |
| Client | `unitree_webrtc_sdk.as2.audio.audio_client.AudioClient` |
| Async twin | `AsyncAudioClient` |
| Constants | `unitree_webrtc_sdk.as2.audio.audio_api` (`ROBOT_API_ID_AUDIO_*`, `TTS_SPEAKER_*`, `VUI_MODE_*`, `AUDIO_ERR_FAILED`) |
| Error code | Every failure is **`100`** (bad JSON, missing key, value out of range, cannot play) |

The service does not answer api_id 1 (`GetServerApiVersion` times out) or unknown api_ids.

## API overview

| Method | api_id | Parameter JSON | Returns | Notes |
|---|---|---|---|---|
| `TtsMaker(text, speaker_id=1)` | 1001 | `{"index": int, "speaker_id": int, "text": str}` | code | Returns as soon as the text is queued |
| `PlayStop(app_name="")` | 1004 | `{"app_name": str}` | code | Stops whatever is playing |
| `GetVolume()` | 1005 | – | `(code, {"volume": int})` | |
| `SetVolume(volume)` | 1006 | `{"volume": 0..100}` | code | Persistent |
| `GetVuiMode()` | 1007 | – | `(code, int)` | |
| `SetVuiMode(mode)` | 1008 | `{"mode": 1..3}` | code | Persistent |
| `PlayWavFile(path)` | 1009 | `{"path": str}` | code | Mono WAV stored on the robot |
| `LedControl(R, G, B)` | 1010 | `{"R": int, "G": int, "B": int}` | code | 0..255 per channel |
| `GetWakeupName()` | 1011 | – | `(code, {"cn_name": str, "en_name": str})` | |
| `SetWakeupName(cn_name=None, en_name=None)` | 1012 | `{"cn_name": str, "en_name": str}` (either key) | code | Persistent |
| `GetAsrEnable()` / `SetAsrEnable(enable)` | 1013 / 1014 | `{"enable": 0 \| 1}` | `(code, int)` / code | |
| `GetOfflineVoiceEnable()` / `SetOfflineVoiceEnable(enable)` | 1015 / 1016 | `{"enable": 0 \| 1}` | `(code, int)` / code | Persistent |

Not available: PlayStream (1003) needs a binary payload that the WebRTC bridge does not forward, and ASR (1002) is not served. To play a local file, upload it to the [Audio Hub](audio-hub.md) or stream it with the WebRTC [`AudioPlayer`](media.md#audioplayer); `PlayWavFile` plays a WAV that is already on the robot.

## As2 specifics

- **Volume.** `voice` and [`vui`](vui.md) set the same speaker volume: `voice` in steps of 1 (0..100), `vui` in steps of 10 (0..10). `SetVolume(35)` here reads back as `3` in `vui`.
- **Playback state.** The robot reports the start and end of speech and WAV playback on `rt/audio_msg`, which the WebRTC bridge does not forward. Allow for the length of the text or file before the next call; the audio hub's [`rt/audiohub/player/state`](audio-hub.md) covers only library playback.

## Example

```python
import time
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.as2.audio.audio_api import TTS_SPEAKER_ENGLISH
from unitree_webrtc_sdk.as2.audio.audio_client import AudioClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="As2").connect()
ChannelFactoryInitialize(conn)

audio = AudioClient()
audio.SetTimeout(5.0)
audio.Init()

code, vol = audio.GetVolume()             # (0, {"volume": 100})
audio.SetVolume(70)
audio.TtsMaker("Hello, I am As2.", TTS_SPEAKER_ENGLISH)
time.sleep(3)
audio.PlayWavFile("/unitree/module/vui_service/wav/ch1.wav")
audio.SetVolume(vol["volume"])
conn.close()
```

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| 100 | `AUDIO_ERR_FAILED` | Any failure: bad JSON, missing key, value out of range, file cannot be played |
