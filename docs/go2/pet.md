# Pet · Go2

The AI pet / role-play assistant: a cloud character that talks through the robot. Needs a Unitree account with cloud balance and an Internet connection.

| | |
|---|---|
| Service | `pet` (`rt/api/pet/request`) |
| Client | `unitree_webrtc_sdk.go2.pet.pet_client.PetClient` |
| Async twin | `AsyncPetClient` |
| Feedback topic | `rt/pet/flowfeedback` (`PET_FEEDBACK_TOPIC`) |

## Reply format

The service answers **every** request with RPC code 0. The real result is in the payload:

```json
{"status": "success" | "failed", "desc": "<text>", "data": <optional result>}
```

`PetClient` turns this into the usual convention:

- `status == "success"`: returns code `0` and `data`.
- `status == "failed"`: returns code **`1`** (`PET_ERR_FAILED`). Getters return `desc` as the value, so you can show the reason.

Unknown api_ids are answered with `status "failed"`.

## API overview

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `GetBackground()` | 1001 | – | `(code, str)`: base64 JPEG (<= 512 px) of the pet's environment |
| `GetRoleList()` | 1002 | – | `(code, list)`: built-in and user-defined roles |
| `GetCharacterList()` | 1003 | – | `(code, list)`: character configurations |
| `SetRole(role_uid, role)` | 1004 | `{"role_uid": str, "role": str}` | code |
| `GetRole()` | 1005 | – | `(code, {"role": str, "role_uid": str, "img_url": str})` (`img_url` optional) |
| `SetSwitch(enable, token="")` | 1006 | `{"enable": 0 \| 1, "token": str}` | code |
| `GetSwitch(lang=None)` | 1007 | `{}` or `{"lang": "chinese" \| "english"}` | `(code, bool)` |
| `Say(content)` | 1008 | `{"content": str}` | code |
| `DefineRole(cmd, data)` | 1009 | `{"cmd": "add" \| "del" \| "modify", "data": {...}}` | code |

### SetRole(role_uid, role)

Selects a role. The pet's conversation memory is reset and the robot speaks a short confirmation.

### SetSwitch(enable, token="")

Turns the pet on or off. Turning it on checks the account's cloud balance with `token` (the Unitree account access token). If the balance is too low, the robot says so and the pet stays off.

### GetSwitch(lang=None)

Returns whether the pet is on. **Side effect:** with `lang` (`"chinese"` or `"english"`), it also **sets and saves** the pet's language.

### Say(content)

Queues `content` as if the user had said it. The pet's answer is spoken and published on `rt/pet/flowfeedback`.

### DefineRole(cmd, data)

Adds, deletes or modifies a user-defined role. `data` holds `uid`, `name`, `lifestyle`, `user_example` and further role fields. `add` and `modify` use the cloud model to build the role. The result is persistent.

## rt/pet/flowfeedback

Same JSON-string format as [`rt/gptflowfeedback`](gpt.md#rtgptflowfeedback): `{"state", "error_desc", "data", "dtype", "id"}`.

## Example

```python
from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.go2.pet.pet_client import PetClient

conn = RobotConnection.from_env().connect()
pet = PetClient(conn)
pet.Init()

code, roles = pet.GetRoleList()
print(code, [r.get("name") for r in roles or []])
print(pet.GetRole())
print(pet.GetSwitch())          # (0, False)
conn.close()
```
