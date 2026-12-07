# Audio Hub · Go2

The robot speaker's audio library (upload, play, pause, delete), the megaphone, and the built-in voice clips.

| | |
|---|---|
| Service | `audiohub` (`rt/api/audiohub/request`) |
| Client | `unitree_webrtc_sdk.go2.audiohub.audiohub_client.AudioHubClient` |
| Async twin | `AsyncAudioHubClient` |
| Constants | `unitree_webrtc_sdk.go2.audiohub.audiohub_api` |
| State topic | `rt/audiohub/player/state` |

Replies use code `0` for success and `1` for a rejected request, unless noted. The service does not answer api_id 1 or api_ids outside its ranges.

To stream live audio from your computer instead of uploading files, see `AudioPlayer` on [Media](media.md).

## API overview

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `GetAudioList()` | 1001 | – | `(code, [{"UNIQUE_ID", "CUSTOM_NAME", "ADD_TIME"}, ...])` |
| `PlayByUUID(unique_id)` | 1002 | `{"unique_id": str}` | code |
| `Pause()` | 1003 | – | code |
| `Resume()` | 1004 | – | code |
| `SetPlayMode(play_mode)` | 1007 | `{"play_mode": str}` | code |
| `Rename(unique_id, new_name)` | 1008 | `{"unique_id": str, "new_name": str}` | code |
| `Delete(unique_id)` | 1009 | `{"unique_id": str}` | code |
| `GetPlayMode()` | 1010 | – | `(code, str)` |
| `PlayOnceByUUID(unique_id)` | 1011 | `{"unique_id": str}` | code |
| `UploadAudioFile(audio, name=None, progress=None)` | 2001 | chunked, see below | `(code, unique_id)` |
| `PlayInternalCorpus(clip)` | 3001..3018 | – | code |
| `EnterMegaphone()` | 4001 | – | code |
| `ExitMegaphone()` | 4002 | – | code |
| `UploadMegaphone(audio)` | 4003 | chunked, see below | code |
| `PlayLongCorpus(corpus_name)` | 5001 | `{"corpus_name": str}` | code |
| `StopLongCorpus()` | 5003 | – | code |

api_ids 1005 (previous) and 1006 (next) are not served (no reply).

## Library

### GetAudioList()

```python
code, files = hub.GetAudioList()
# [{"UNIQUE_ID": "3f2c...", "CUSTOM_NAME": "bark", "ADD_TIME": <int>}, ...]  sorted by ADD_TIME, newest first
```

### UploadAudioFile(audio, name=None, progress=None)

Adds a file to the library and returns `(code, unique_id)`.

| Argument | Description |
|---|---|
| `audio` | A path, or WAV data as `bytes`. `.wav` files are sent as they are. Other formats (mp3, ogg, ...) are converted to WAV with `pydub`, which needs the `[audio]` extra and `ffmpeg`. |
| `name` | Library name. It must be unique. Default: the file name without extension, or `audio_<timestamp>` for bytes. |
| `progress` | `progress(sent_chunks, total_chunks)` after each chunk. |

The robot plays only **WAV** data. The file can be at most **14 MiB** of WAV. The client checks the size first and returns `(-1, None)` for larger files.

The WAV is base64-encoded and sent in chunks of 16384 characters (api 2001). Each chunk:

```json
{"file_name": "bark", "file_type": "wav", "file_size": 123456, "create_time": 1733550000000,
 "block_content": "<base64 chunk>", "current_block_index": 1, "total_block_number": 8}
```

Intermediate chunks are answered with `{"current_block_index": n}`. The last chunk is answered with code 0, or with:

- **`-1`**: the file is larger than 14 MiB, or
- **`-2`**: a file with this name already exists.

After the upload, the client looks the new file up by name and returns its `UNIQUE_ID`. Uploads take a while; raise the timeout with `hub.SetTimeout(10.0)`.

### PlayByUUID(unique_id) / PlayOnceByUUID(unique_id)

`PlayByUUID` plays a library file and continues according to the play mode. `PlayOnceByUUID` plays it once and ignores the play mode. An unknown id returns `1`. While a file plays, the voice module is switched off.

### Pause() / Resume()

Pause and resume the current file.

### SetPlayMode(play_mode) / GetPlayMode()

| Value | Constant | Behaviour |
|---|---|---|
| `"single_cycle"` | `AUDIOHUB_PLAY_MODE_SINGLE_CYCLE` | Repeat the current file |
| `"no_cycle"` | `AUDIOHUB_PLAY_MODE_NO_CYCLE` | Play once |
| `"list_loop"` | `AUDIOHUB_PLAY_MODE_LIST_LOOP` | Play the whole library in a loop |

The play mode is persistent.

### Rename(unique_id, new_name) / Delete(unique_id)

`Rename` returns `1` on failure. `Delete` removes the file from the library (and stops it if it is playing). It always returns 0.

## Built-in clips

### PlayInternalCorpus(clip)

Plays one of the built-in voice prompts, api_id `3000 + clip`. The language follows the robot's region setting (Chinese prompts for the CN region, the international set elsewhere). The robot replies with code 0 only when no other built-in prompt is playing; otherwise the request gets no reply and the client returns `3104`. While a prompt plays, the user player is paused.

| clip | Constant | Prompt |
|---|---|---|
| 1 | `AUDIOHUB_CORPUS_START_OBSTACLE_AVOIDANCE` | Obstacle avoidance started |
| 2 | `AUDIOHUB_CORPUS_EXIT_OBSTACLE_AVOIDANCE` | Obstacle avoidance exited |
| 3 | `AUDIOHUB_CORPUS_START_COMPANION_MODE` | Companion mode started |
| 4 | `AUDIOHUB_CORPUS_EXIT_COMPANION_MODE` | Companion mode exited |
| 5 | `AUDIOHUB_CORPUS_LOCALIZATION_SUCCEEDED` | Localization succeeded |
| 6 | `AUDIOHUB_CORPUS_LOCALIZATION_FAILED` | Localization failed |
| 7 | `AUDIOHUB_CORPUS_MAPPING_STARTED` | Mapping started |
| 8 | `AUDIOHUB_CORPUS_MAPPING_STOPPED` | Mapping stopped |
| 9 | `AUDIOHUB_CORPUS_NAVIGATION_STARTED` | Navigation started |
| 10 | `AUDIOHUB_CORPUS_NAVIGATION_STOPPED` | Navigation stopped |
| 11 | `AUDIOHUB_CORPUS_PATROL_POINT_ADDED` | Patrol point added |
| 12 | `AUDIOHUB_CORPUS_PATROL_POINTS_CLEARED` | Patrol points cleared |
| 13 | `AUDIOHUB_CORPUS_PATROL_STARTED` | Patrol started |
| 14 | `AUDIOHUB_CORPUS_PATROL_STOPPED` | Patrol stopped |
| 15 | `AUDIOHUB_CORPUS_CHARGE_FAILED` | Charging failed |
| 16 | `AUDIOHUB_CORPUS_CHARGE_STARTED` | Charging started |
| 17 | `AUDIOHUB_CORPUS_CHARGE_STOPPED` | Charging stopped |
| 18 | `AUDIOHUB_CORPUS_CHARGE_SUCCEEDED` | Charging succeeded |

### PlayLongCorpus(corpus_name) / StopLongCorpus()

Plays a built-in long clip (mp3) by file name, for example `"vui_cn_music_1.mp3"` (the robot ships `vui_cn_music_1.mp3` to `vui_cn_music_10.mp3`). The call replies at once. It is skipped while the user player is playing. When the clip ends, the robot sends an **unsolicited response with api_id 5002** (`AUDIOHUB_API_ID_LONG_CORPUS_COMPLETED`) as a completion notice. `StopLongCorpus()` stops it.

## Megaphone

```python
hub.EnterMegaphone()
hub.UploadMegaphone("announcement.wav")    # plays right away
hub.ExitMegaphone()
```

`UploadMegaphone(audio)` sends a clip (path or WAV bytes, same conversion as `UploadAudioFile`) in base64 chunks of 16384 characters:

```json
{"current_block_index": 1, "total_block_number": 3, "block_content": "<base64 chunk>"}
```

Each chunk is answered with code 0. On the last chunk, the robot plays the clip once (it must be in megaphone mode) and then discards it. The first chunk of a new clip interrupts the one that is playing.

## Player state topic

`rt/audiohub/player/state` is published every 250 ms. The payload is a JSON **string**:

```json
{"play_state": "in_use", "is_playing": true,
 "current_audio_unique_id": "3f2c...", "current_audio_custom_name": "bark"}
```

`play_state` is `"in_use"` or `"not_in_use"`.

## Example

```python
import json, time
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize, ChannelSubscriber
from unitree_webrtc_sdk.go2.audiohub.audiohub_api import AUDIOHUB_PLAYER_STATE_TOPIC
from unitree_webrtc_sdk.go2.audiohub.audiohub_client import AudioHubClient

conn = RobotConnection.from_env().connect()
ChannelFactoryInitialize(conn)

hub = AudioHubClient()
hub.SetTimeout(10.0)
hub.Init()

code, uid = hub.UploadAudioFile("bark.wav", progress=lambda i, n: print(f"{i}/{n}"))
state = ChannelSubscriber(AUDIOHUB_PLAYER_STATE_TOPIC)
state.Init(None, 1)

hub.PlayOnceByUUID(uid)
time.sleep(1)
while (s := state.Read(2)) and json.loads(s)["is_playing"]:
    time.sleep(0.5)
hub.Delete(uid)
conn.close()
```

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| 1 | `AUDIOHUB_ERR_REJECTED` | Request rejected (unknown id, rename failed, bad parameter) |
| -1 | `AUDIOHUB_ERR_FILE_TOO_BIG` | Upload larger than 14 MiB (`AUDIOHUB_MAX_FILE_SIZE`) |
| -2 | `AUDIOHUB_ERR_NAME_NOT_UNIQUE` | Upload name already exists |
