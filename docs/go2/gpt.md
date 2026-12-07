# GPT · Go2

The cloud voice assistant: send a question as text, receive the streamed answer and the spoken reply. Available on Go2 Pro and EDU bound to a Unitree account, with an Internet connection.

| | |
|---|---|
| Service | `gpt` (`rt/api/gpt/request`) |
| Client | `unitree_webrtc_sdk.go2.gpt.gpt_client.GptClient` |
| Async twin | `AsyncGptClient` |
| Answer topic | `rt/gptflowfeedback` (`GPT_FEEDBACK_TOPIC`) |

## API overview

| Method | api_id | Parameter | Returns |
|---|---|---|---|
| `Ask(text)` | 1001 | raw text (**not** JSON) | code |

### Ask(text)

Queues `text` as a question for the assistant. The robot replies at once with code 0 and data `"ack"`. The answer does **not** come in the RPC reply. It is streamed on `rt/gptflowfeedback`, and the robot speaks it.

- The service ignores the api_id and always answers with api_id 1001. `GptClient` uses 1001, so replies match.
- The service takes at most one question per 0.2 s. A second question sent within the same 0.2 s is dropped, even though it is acknowledged.

## rt/gptflowfeedback

Each message is a JSON **string**:

```json
{"state": "continue", "error_desc": "no error", "data": "<text chunk>", "dtype": "text", "id": "<tts id>"}
```

| Field | Values |
|---|---|
| `state` | `"continue"` while streaming, `"finish"` at the end; `"function_call"` when the answer triggers a robot action |
| `data` | Text chunk (or action data) |
| `dtype` | `"text"`, `"function_call"`, `"image"`, `"image_patch"`, `"image_finish"` |
| `error_desc` | `"no error"` or an error description |
| `id` | Id of the spoken reply the chunk belongs to |

## Example

```python
import json
from unitree_webrtc_sdk import RobotConnection, ChannelSubscriber
from unitree_webrtc_sdk.go2.gpt.gpt_client import GptClient, GPT_FEEDBACK_TOPIC

conn = RobotConnection.from_env().connect()

def on_feedback(msg):
    m = json.loads(msg)
    if m.get("dtype") == "text":
        print(m["data"], end="", flush=True)

fb = ChannelSubscriber(GPT_FEEDBACK_TOPIC, connection=conn)
fb.Init(on_feedback)

gpt = GptClient(conn)
gpt.Init()
gpt.Ask("What can you do?")
```
