# Audio Hub · As2

The speaker's audio library (upload, play, pause, delete), the megaphone and the built-in voice clips. Same service and client as on Go2; the full method reference is on [Go2 Audio Hub](../go2/audio-hub.md).

| | |
|---|---|
| Service | `audiohub` (`rt/api/audiohub/request`) |
| Client | `unitree_webrtc_sdk.as2.audiohub.audiohub_client.AudioHubClient` (re-exports the Go2 client) |
| Async twin | `AsyncAudioHubClient` |
| State topic | `rt/audiohub/player/state` |

| Method | api_id | Returns |
|---|---|---|
| `GetAudioList()` | 1001 | `(code, [{"UNIQUE_ID", "CUSTOM_NAME", "ADD_TIME"}, ...])` |
| `PlayByUUID(unique_id)` | 1002 | code |
| `Pause()` / `Resume()` | 1003 / 1004 | code |
| `SetPlayMode(play_mode)` / `GetPlayMode()` | 1007 / 1010 | code / `(code, str)` |
| `Rename(unique_id, new_name)` / `Delete(unique_id)` | 1008 / 1009 | code |
| `PlayOnceByUUID(unique_id)` | 1011 | code |
| `UploadAudioFile(audio, name=None, progress=None)` | 2001 | `(code, unique_id)` |
| `PlayInternalCorpus(clip)` | 3001..3018 | code |
| `EnterMegaphone()`, `ExitMegaphone()`, `UploadMegaphone(audio)` | 4001, 4002, 4003 | code |
| `PlayLongCorpus(corpus_name)`, `StopLongCorpus()` | 5001, 5003 | code |

Replies use code `0` for success and `1` for a rejected request. The service does not answer api_id 1 or unknown api_ids.

## As2 specifics

- `rt/audiohub/player/state` reports `is_playing` and the current file while the library plays.
- `PlayLongCorpus` plays one of the built-in clips `vui_cn_music_1.mp3` to `vui_cn_music_10.mp3`. It replies `0` at once, also for a name that does not exist, and it does not show in `rt/audiohub/player/state`; completion arrives as an unsolicited api_id 5002 response (see [Go2 Audio Hub](../go2/audio-hub.md#playlongcorpuscorpus_name--stoplongcorpus)).
- To stream audio from your computer instead of uploading files, use the WebRTC [`AudioPlayer`](media.md#audioplayer).
- Speech (TTS) and the robot's own WAV files go through [Audio](audio.md).

## Example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.as2.audiohub.audiohub_client import AudioHubClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="As2").connect()
ChannelFactoryInitialize(conn)

hub = AudioHubClient()
hub.SetTimeout(10.0)
hub.Init()
code, uid = hub.UploadAudioFile("greeting.mp3", name="greeting")
hub.PlayByUUID(uid)
conn.close()
