# GPT · R1

The voice assistant: questions as text, persona, knowledge base, exhibition entries, voices and custom LLM endpoint.

| | |
|---|---|
| Service | `gpt` (`rt/api/gpt/request`) |
| Client | `unitree_webrtc_sdk.r1.gpt.gpt_client.GptClient` |
| Async twin | `AsyncGptClient` |
| Constants | `unitree_webrtc_sdk.r1.gpt.gpt_api` (`GPT_API_ID_*`, `GPT_FEEDBACK_TOPIC`, `GPT_ERR_FAILED`) |
| Answer topic | `rt/gptflowfeedback` |

## Reply format

The service always replies with code 0. The payload carries the result:

```json
{"status": "success", "desc": "...", "data": ...}
```

The client unpacks it:

| Reply | Client returns |
|---|---|
| `"status": "success"` | `0`, and for getters `(0, data)` |
| `"status": "failed"` | **`1`** (`GPT_ERR_FAILED`). Getters that return the raw data give `(1, desc)`. |

Unknown api_ids are also answered with `"failed"`, so they return 1.

Changing the role, the knowledge base or the LLM settings makes the assistant reconnect.

## API overview

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `Ask(text)` | 1001 | `{"content": str}` | code |
| `AddExhibition(items)` | 1002 | `[{"id": ..., ...}, ...]` | code |
| `QueryExhibition()` | 1003 | – | `(code, list)` |
| `DeleteExhibition(ids)` | 1004 | `[{"id": ...}, ...]` | code |
| `GetKnowledgeTemplate()` | 1005 | – | `(code, data)` |
| `UploadKnowledge(uid, content)` | 1006 | `[{"uid": str, "content": str}]` | code |
| `GetKnowledge()` | 1007 | – | `(code, [{"uid", "content"}, ...])` |
| `DeleteKnowledge(uid)` | 1008 | `[{"uid": str}]` | code |
| `GetLlmApi()` | 1009 | – | `(code, {"enable", "websocket", "token", "api"})` |
| `UpdateLlmApi(**fields)` | 1010 | `{"enable"?, "websocket"?, "token"?, "api"?}` | code |
| `GetAutoNav()` | 1011 | – | `(code, {"enable": int, "auto_nav_interval": int})` |
| `SetAutoNav(enable, auto_nav_interval=None)` | 1012 | `{"enable": int, "auto_nav_interval"?: int}` | code |
| `SetRole(name)` | 1013 | `{"name": str}` | code |
| `GetRole()` | 1014 | – | `(code, str)` |
| `SetGesture(enable)` | 1015 | `{"enable": int}` | code |
| `Interrupt(uid="")` | 1019 | `{"uid": str}` | code |
| `GetTuneList()` | 1022 | – | `(code, [{"speaker_id", "name", "en_name", ...}, ...])` |
| `SetTune(speaker_id)` | 1023 | `{"speaker_id": str}` | code |
| `GetTune()` | 1024 | – | `(code, str)` |

## Methods

### Ask(text) / Interrupt(uid="")

`Ask` queues `text` as if it had been spoken to the robot. The reply comes at once; the answer streams on [`rt/gptflowfeedback`](#rtgptflowfeedback) and the robot speaks it. `Interrupt()` stops the current answer.

### SetRole(name) / GetRole()

The assistant's persona name.

### SetGesture(enable)

Gestures while talking on (`1`) or off (`0`).

### GetTuneList() / SetTune(speaker_id) / GetTune()

The assistant's voices. `GetTuneList()` lists them (`speaker_id`, `name`, `en_name`, ...). `SetTune` selects one by `speaker_id`; `GetTune()` returns the selected `speaker_id`.

### Knowledge base

Markdown documents the assistant uses for its answers, keyed by `uid`.

| Method | Description |
|---|---|
| `GetKnowledgeTemplate()` | Template for a document |
| `GetKnowledge()` | All documents, `[{"uid", "content"}, ...]` |
| `UploadKnowledge(uid, content)` | Add a document, or replace the one with the same `uid` |
| `DeleteKnowledge(uid)` | Delete a document |

### Exhibition entries

| Method | Description |
|---|---|
| `QueryExhibition()` | List the entries |
| `AddExhibition(items)` | Add or update entries; each is a dict with an `id` |
| `DeleteExhibition(ids)` | Delete entries by `id` |

### GetAutoNav() / SetAutoNav(enable, auto_nav_interval=None)

The assistant's auto-navigation switch and its interval. Omit `auto_nav_interval` to keep the current value.

### GetLlmApi() / UpdateLlmApi(**fields)

The custom LLM endpoint: `enable`, `websocket`, `token`, `api`. `UpdateLlmApi` changes only the keys you pass:

```python
gpt.UpdateLlmApi(enable=1, api="https://example.com/v1")
```

**Caution:** `GetLlmApi()` returns the **stored access token** in clear text. Do not log or share its output.

## rt/gptflowfeedback

Each message is a JSON string (`GPT_FEEDBACK_TOPIC`):

```json
{"state": "continue", "error_desc": "", "data": "<text chunk>", "dtype": "text", "id": "<answer id>"}
```

| Field | Values |
|---|---|
| `state` | `"continue"` while streaming, `"finish"` at the end, `"Error1"` / `"Error2"` on errors |
| `error_desc` | Error description |
| `data` | Text chunk (or other data, see `dtype`) |
| `dtype` | `"text"` for answer text; other values for non-text content |
| `id` | Id of the answer the chunk belongs to |

## Example

```python
import json
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize, ChannelSubscriber
from unitree_webrtc_sdk.r1.gpt.gpt_api import GPT_FEEDBACK_TOPIC
from unitree_webrtc_sdk.r1.gpt.gpt_client import GptClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="R1").connect()
ChannelFactoryInitialize(conn)

def on_feedback(msg):
    m = json.loads(msg)
    if m.get("dtype") == "text":
        print(m["data"], end="", flush=True)
    if m.get("state") == "finish":
        print()

ChannelSubscriber(GPT_FEEDBACK_TOPIC).Init(on_feedback)

gpt = GptClient()
gpt.SetTimeout(5.0)
gpt.Init()
print(gpt.GetRole())                   # (0, '<persona name>')
gpt.UploadKnowledge("opening_hours", "# Opening hours\nWe are open 9:00 to 18:00.")
gpt.Ask("When are you open?")
```

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| 1 | `GPT_ERR_FAILED` | The service reported `"status": "failed"` (refused request or unknown api_id) |
