# VUI · As2

Speaker volume, searchlight brightness and the LED.

| | |
|---|---|
| Service | `vui` (`rt/api/vui/request`) |
| Client | `unitree_webrtc_sdk.as2.vui.vui_client.VuiClient` |
| Async twin | `AsyncVuiClient` (`QuitLed` is a plain method in both) |
| Constants | `VUI_API_ID_*`, `VUI_LED_COLORS`, `VUI_COLOR`, `VUI_ERR_FAILED` (from `unitree_webrtc_sdk.go2.vui.vui_api`, re-exported) |
| Error code | Every failure is **`100`** |

The same requests as on Go2 ([Go2 VUI](../go2/vui.md)) for volume, brightness and the LED. As2 does not serve the Go2 voice-module switch (1001, 1002) or GPS switch (1010, 1011); the As2 client leaves them out. The service does not answer api_id 1 or unknown api_ids.

## API overview

| Method | api_id | Parameter JSON | Returns | Notes |
|---|---|---|---|---|
| `SetVolume(level)` | 1003 | `{"volume": 0..10}` | code | Persistent |
| `GetVolume()` | 1004 | – | `(code, int)` | |
| `SetBrightness(level)` | 1005 | `{"brightness": 0..10}` | code | Searchlight; 0 = off |
| `GetBrightness()` | 1006 | – | `(code, int)` | |
| `SetLed(color, time=5, flash_cycle=None)` | 1007 | `{"color": str, "time": int, "flash_cycle": int}` | code | LED effect |
| `QuitLed()` | 1008 | – | code | No reply (sent no-reply) |

## Methods

### SetVolume(level) / GetVolume()

Speaker volume, `0` to `10`. It is the same volume as [`AudioClient.SetVolume`](audio.md) in steps of 10: `voice` volume 35 reads back as `3` here. Out of range, the client returns `100` without sending the request: the robot answers `100` for such a value but applies it anyway.

### SetBrightness(level) / GetBrightness()

Searchlight brightness, `0` (off) to `10`. Out of range returns `100`.

### SetLed(color, time=5, flash_cycle=None)

| Argument | Meaning |
|---|---|
| `color` | One of `VUI_LED_COLORS`: `"white"`, `"red"`, `"yellow"`, `"blue"`, `"green"`, `"cyan"`, `"purple"` (`VUI_COLOR.*`) |
| `time` | Duration in seconds |
| `flash_cycle` | Blink period in ms, 500 .. `time` × 1000; omit for a solid light |

An unknown colour returns `100`.

### QuitLed()

Ends the effect started by `SetLed`. The robot never replies, so the client sends it without waiting and returns 0.

## Example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.as2.vui.vui_client import VuiClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="As2").connect()
ChannelFactoryInitialize(conn)

vui = VuiClient()
vui.Init()
code, level = vui.GetVolume()              # (0, 10)
vui.SetBrightness(5)                       # searchlight on
vui.SetLed("green", time=3, flash_cycle=500)
vui.SetBrightness(0)
conn.close()
```
