# VUI · Go2

Voice module power, speaker volume, head-light brightness, body LED and GPS switch.

| | |
|---|---|
| Service | `vui` (`rt/api/vui/request`) |
| Client | `unitree_webrtc_sdk.go2.vui.vui_client.VuiClient` |
| Async twin | `AsyncVuiClient` (`QuitLed` is a plain method in both) |
| Constants | `unitree_webrtc_sdk.go2.vui.vui_api` (`VUI_API_ID_*`, `VUI_LED_COLORS`, `VUI_COLOR`) |
| Error code | Every failure is **`100`** (bad value, busy, or not acknowledged) |

The service does not answer api_id 1 (`GetServerApiVersion` times out) or unknown api_ids.

## API overview

| Method | api_id | Parameter JSON | Returns | Notes |
|---|---|---|---|---|
| `SetSwitch(enable)` | 1001 | `{"enable": 0 \| 1}` | code | Voice module on/off; persistent |
| `GetSwitch()` | 1002 | – | `(code, int)` | |
| `SetVolume(level)` | 1003 | `{"volume": 0..10}` | code | Replies at once; persistent |
| `GetVolume()` | 1004 | – | `(code, int)` | |
| `SetBrightness(level)` | 1005 | `{"brightness": 0..10}` | code | Head light; reply waits for the light controller (<= 1 s) |
| `GetBrightness()` | 1006 | – | `(code, int)` | |
| `SetLed(color, time=5, flash_cycle=None)` *(extension)* | 1007 | `{"color": str, "time": int, "flash_cycle": int}` | code | Body LED effect |
| `QuitLed()` *(extension)* | 1008 | – | code | No reply (sent no-reply) |
| `GetGpsSwitch()` *(extension)* | 1010 | – | `(code, int)` | |
| `SetGpsSwitch(enable)` *(extension)* | 1011 | `{"enable": 0 \| 1}` | code | Persistent |

*Extension* = extra robot function.

## Methods

### SetSwitch(enable) / GetSwitch()

Powers the voice module (offline voice commands) on (`1`) or off (`0`). The value is persistent. Any value other than 0 or 1 returns `100`.

### SetVolume(level) / GetVolume()

Speaker volume, `0` to `10`. The robot replies with code 0 immediately and then applies the level. Values above 10 return `100`.

### SetBrightness(level) / GetBrightness()

Head-light brightness, `0` to `10`. The reply is sent when the light controller acknowledges, within 1 s. It is `100` on timeout, when a previous brightness change is still in progress, or for values above 10. Setting the current value replies 0 at once.

### SetLed(color, time=5, flash_cycle=None)

Lights the body LED for `time` seconds.

| Argument | Values |
|---|---|
| `color` | `"white"`, `"red"`, `"yellow"`, `"blue"`, `"green"`, `"cyan"`, `"purple"` (`VUI_LED_COLORS`, or `VUI_COLOR.RED` etc.). Anything else returns `100`. |
| `time` | Duration in seconds. |
| `flash_cycle` | Blink period in ms, from 500 to `time * 1000`. Out of range returns `100`. Omit it for a solid light. |

### QuitLed()

Stops the effect started by `SetLed`. The robot never replies to this api_id, so the client sends it no-reply and returns 0 once queued.

### GetGpsSwitch() / SetGpsSwitch(enable)

GPS switch state, `0` or `1`. Persistent.

## Example

```python
import time
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.go2.vui.vui_api import VUI_COLOR
from unitree_webrtc_sdk.go2.vui.vui_client import VuiClient

conn = RobotConnection.from_env().connect()
ChannelFactoryInitialize(conn)

vui = VuiClient()
vui.SetTimeout(3.0)
vui.Init()

code, volume = vui.GetVolume()
code, brightness = vui.GetBrightness()
vui.SetBrightness(10)
vui.SetBrightness(brightness or 0)

vui.SetLed(VUI_COLOR.CYAN, time=4, flash_cycle=500)   # blink cyan for 4 s
time.sleep(2)
vui.QuitLed()
conn.close()
```

## Relation to other services

While the [Audio Hub](audio-hub.md) plays a file, it switches the voice module off and on again through this service. The current volume and brightness are also published on `rt/multiplestate` (see [Topics](topics.md#rtmultiplestate)).
