# Audio Hub · G1

The robot speaker's audio library: upload, list, play, rename and delete audio files.

| | |
|---|---|
| Service | `audiohub` (`rt/api/audiohub/request`) |
| Client | `unitree_webrtc_sdk.g1.audiohub.audiohub_client.AudioHubClient` |
| Async twin | `AsyncAudioHubClient` |
| Player | `unitree_webrtc_sdk.g1.audiohub.audio_player.AudioPlayer` (upload + play in one call) |
| Constants | `unitree_webrtc_sdk.g1.audiohub.audiohub_api` (`AUDIOHUB_API_ID_*`, `AUDIOHUB_MAX_FILE_SIZE`, `AUDIOHUB_MAX_DURATION`, `AUDIOHUB_SAMPLE_RATE`, `AUDIOHUB_ERR_*`) |
| State topic | `rt/audio_msg/filter` (see [Audio & VUI](audio.md#playback-state-topic)) |

The service does not answer api_id 1 or unknown api_ids. Library files are played through the [Audio & VUI](audio.md) (`voice`) service.

G1's audio hub is the same as R1's and smaller than Go2's: there are no play modes, no pause / resume, no megaphone and no built-in clips.

**To play a local file, use [`AudioPlayer`](#audioplayer)**: it converts, uploads, plays and removes the file in one call.

## AudioPlayer

```python
from unitree_webrtc_sdk.g1.audiohub.audio_player import AudioPlayer

player = AudioPlayer()              # AudioPlayer(connection=None, keep=False)
player.Play("greeting.mp3")         # returns 0 when the robot has finished playing
```

| Member | Description |
|---|---|
| `Play(path, name=None)` | Convert `path` (a path or `bytes`, any format `pydub` reads) to 16 kHz mono WAV, upload it, play it and block until playback ends. Returns 0 or an [error code](#error-codes). Raises `ValueError` for audio longer than 3 minutes or larger than 10 MB as WAV. |
| `await play_async(path, name=None)` | Same, as a coroutine. |
| `Stop()` / `await stop_async()` | Stop the current playback. |
| `Close()` | Stop listening for the playback state. |

Files play one after another; a second `Play` waits for the first. By default each file is removed from the library after it has played. With `keep=True` it stays (named `sdk_<hash>` unless `name` is given), shows up in the app's player list, and the next `Play` of the same audio skips the upload.

### Audio format

| | |
|---|---|
| Format | WAV, 16 kHz, mono, 16-bit (`AUDIOHUB_SAMPLE_RATE`) |
| Size | at most 10 MB (`AUDIOHUB_MAX_FILE_SIZE`) |
| Length | at most 3 minutes (`AUDIOHUB_MAX_DURATION`) |

Other formats and rates are converted with `pydub` (the `[audio]` extra, plus `ffmpeg` for mp3 / ogg / ...). For speech, render it at full volume; for live text use [`AudioClient.TtsMaker`](audio.md) instead.

## API overview

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `GetAudioList()` | 1001 | – | `(code, [{"UNIQUE_ID", "CUSTOM_NAME", "ADD_TIME"}, ...])` |
| `PlayByUUID(unique_id)` | 1002 | `{"unique_id": str}` | code |
| `Rename(unique_id, new_name)` | 1003 | `{"unique_id": str, "new_name": str}` | code |
| `Delete(unique_id)` | 1004 | `{"unique_id": str}` | code |
| `Stop()` | 1005 | – | code |
| `UploadAudioFile(audio, name=None, progress=None)` | 2001 | chunked, see below | `(code, unique_id)` |

## Methods

### GetAudioList()

```python
code, files = hub.GetAudioList()
# [{"UNIQUE_ID": "3f2c...", "CUSTOM_NAME": "chime", "ADD_TIME": <int>}, ...]  newest first
```

The raw reply is `{"audio_list": [...]}`.

### PlayByUUID(unique_id)

Plays a library file once. An unknown id returns `1`. Other non-zero codes come from the `voice` service (for example `100` if the file cannot be played). Playback start and end are reported on `rt/audio_msg/filter`.

### Stop()

Stops the playback.

### Rename(unique_id, new_name) / Delete(unique_id)

`Rename` returns `1` if the id is not found. `Delete` removes the file from the library and always returns 0.

### UploadAudioFile(audio, name=None, progress=None)

Adds a file to the library and returns `(code, unique_id)`.

| Argument | Description |
|---|---|
| `audio` | A path, or audio data as `bytes`. |
| `name` | Library name. It must be unique. Default: the file name without extension, or `audio_<timestamp>` for bytes. |
| `progress` | `progress(sent_chunks, total_chunks)` after each chunk. |

**The robot plays 16 kHz mono 16-bit WAV** (stereo files do not play correctly). The client prepares the data with `load_mono_wav(audio)` (in `audiohub_client`):

- a WAV already in that format is sent unchanged;
- anything else (other rates, stereo, mp3, ogg, ...) is converted with `pydub`, which needs the `[audio]` extra and `ffmpeg`.

The WAV can be at most **10 MB** (`AUDIOHUB_MAX_FILE_SIZE`); the client checks the size first and returns `(-1, None)` for larger files. Keep clips under 3 minutes.

The WAV is base64-encoded and sent in chunks of 16384 characters (api_id 2001). Each chunk:

```json
{"file_name": "chime", "file_size": 123456, "create_time": 1733550000000,
 "block_content": "<base64 chunk>", "current_block_index": 1, "total_block_number": 8}
```

`current_block_index` starts at 1. The last chunk is answered with code 0, or with:

- **`-1`**: the file is too large, or
- **`-2`**: a file with this name already exists.

After the upload, the client looks the new file up by name and returns its `UNIQUE_ID`. Uploads take a while; raise the timeout with `hub.SetTimeout(10.0)`.

## Example (step by step)

What `AudioPlayer.Play` does, with the client methods:

```python
import json, threading
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize, ChannelSubscriber
from unitree_webrtc_sdk.g1.audiohub.audiohub_client import AudioHubClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="G1").connect()
ChannelFactoryInitialize(conn)

hub = AudioHubClient()
hub.SetTimeout(10.0)
hub.Init()

ended = threading.Event()
ChannelSubscriber("rt/audio_msg/filter").Init(
    lambda s: json.loads(s).get("play_state") == 0 and ended.set())

code, uid = hub.UploadAudioFile("chime.wav", progress=lambda i, n: print(f"{i}/{n}"))
if code == 0 and uid:
    hub.PlayByUUID(uid)
    ended.wait(30)
    hub.Delete(uid)
conn.close()
```

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| 1 | `AUDIOHUB_ERR_REJECTED` | Request rejected (unknown unique_id, rename failed) |
| -1 | `AUDIOHUB_ERR_FILE_TOO_BIG` | Upload larger than 10 MB |
| -2 | `AUDIOHUB_ERR_NAME_NOT_UNIQUE` | Upload name already exists |
| 100 | | From `PlayByUUID`: the `voice` service could not play the file |
