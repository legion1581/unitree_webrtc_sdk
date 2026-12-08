# Arm · H2

Upper-body gestures (presets) and taught actions: record an arm motion by moving the arms by hand, then play it back.

| | |
|---|---|
| Service | `arm` (`rt/api/arm/request`) |
| Client | `unitree_webrtc_sdk.h2.arm.h2_arm_action_client.H2ArmActionClient` |
| Async twin | `AsyncH2ArmActionClient` |
| Constants | `unitree_webrtc_sdk.h2.arm.h2_arm_action_api` (`action_map`, `ARM_ACTION_RELEASE`, `H2_ARM_ACTION_FSM_IDS`, `ROBOT_API_ID_ARM_ACTION_*`, `ARM_ACTION_ERR_*`, `ARM_ACTION_STATE_TOPIC`) |
| State tracking | `ArmActionStateMonitor` (same module as the client), topic `rt/arm/action/state` |
| API version | none: api_id 1 and unknown api_ids return `3103` |

```python
from unitree_webrtc_sdk.h2.arm.h2_arm_action_api import action_map
from unitree_webrtc_sdk.h2.arm.h2_arm_action_client import H2ArmActionClient

arm = H2ArmActionClient()
arm.Init()
arm.ExecuteAction(action_map["clap"])        # returns when the gesture has finished
arm.ExecuteAction(action_map["hands up"])    # holds the final pose ...
arm.ExecuteAction(99)                        # ... until released
```

**Gestures need PhaseWalk (703)** (`H2_ARM_ACTION_FSM_IDS`), after `LocoClient.PhaseWalk()`. In any other state, HybridWalk (601) included, the service answers `7404`. The robot keeps balancing and can walk meanwhile.

The `sport` service has the handshake task (`ShakeHand`, see [Loco](loco.md#shakehandstage--settaskidtask_id)) and whole-body [dances](loco.md#dances). The service is the same as on [G1](../g1/arm.md); H2 has the presets below.

## API overview

| Method | api_id | Parameter JSON | Returns | Notes |
|---|---|---|---|---|
| `ExecuteAction(action_id)` <span class="clip-open" data-robot="h2" data-clips="arm_two-hand_kiss:two-hand kiss,arm_left_kiss:left kiss,arm_right_kiss:right kiss,arm_hands_up:hands up,arm_clap:clap,arm_high_five:high five,arm_hug:hug,arm_heart:heart,arm_right_heart:right heart,arm_reject:reject,arm_right_hand_up:right hand up,arm_x-ray:x-ray,arm_face_wave:face wave,arm_high_wave:high wave,arm_shake_hand:shake hand,arm_box_win_left:box win left,arm_box_win_right:box win right,arm_box_win_both:box win both,arm_right_arm_forward:right arm forward,arm_right_hand_on_mouth:right hand on mouth,arm_hand_on_heart:hand on heart,arm_hands_up_right:hands up right,arm_emphasize:emphasize,arm_forward_push:forward push,arm_nod:nod,arm_shake_head:shake head"></span> | 7106 | `{"action_id": int}` | code | Returns when the gesture has finished |
| `GetActionList()` | 7107 | – | `(code, [presets, taught])` | |
| `ExecuteCustomAction(action_name)` | 7108 | `{"action_name": str}` | code | Returns after about 0.3 s; plays in the background |
| `StopCustomAction()` | 7113 | – | code | |
| `RenameCustomAction(pre_name, new_name)` | 7109 | `{"pre_name": str, "new_name": str}` | code | |
| `DeleteTeachAction(action_name)` | 7112 | `{"action_name": str}` | code | |
| `StartTeach(action_name)` | 7110 | `{"action_name": str}` | code | Start recording |
| `TeachHeartbeat()` | 7110 | `{"heartbeat": true}` | code | Any non-empty parameter while teaching |
| `StopTeach()` | 7110 | `""` (empty parameter) | code | Stop recording and save |
| `PauseTeach(pause=True)` | 7111 | `{"pause": bool}` | code | |

## Preset gestures

`ExecuteAction(id)` plays a preset. `action_map` maps a short name to the id; `GetActionList()` reports the robot's own names. Time is how long `ExecuteAction` takes, including the move into the start pose.

| id | `action_map` key | Name in `GetActionList` | Time (s) | Holds pose | Notes |
|---|---|---|---|---|---|
| 99 | `"release arm"` | `release_arm` |  |  | releases a held pose |
| 11 | `"two-hand kiss"` <span class="clip-open" data-robot="h2" data-clips="arm_two-hand_kiss:two-hand kiss"></span> | `blow_kiss_with_both_hands` | 4.6 | no |  |
| 12 | `"left kiss"` <span class="clip-open" data-robot="h2" data-clips="arm_left_kiss:left kiss"></span> | `blow_kiss_with_left_hand` | 4.5 | no |  |
| 13 | `"right kiss"` <span class="clip-open" data-robot="h2" data-clips="arm_right_kiss:right kiss"></span> | `blow_kiss_with_right_hand` | 4.5 | no |  |
| 15 | `"hands up"` <span class="clip-open" data-robot="h2" data-clips="arm_hands_up:hands up"></span> | `both_hands_up` | 1.5 | yes |  |
| 17 | `"clap"` <span class="clip-open" data-robot="h2" data-clips="arm_clap:clap"></span> | `clamp` | 3.7 | no |  |
| 18 | `"high five"` <span class="clip-open" data-robot="h2" data-clips="arm_high_five:high five"></span> | `high_five` | 1.5 | yes |  |
| 19 | `"hug"` <span class="clip-open" data-robot="h2" data-clips="arm_hug:hug"></span> | `hug` | 2.5 | yes |  |
| 20 | `"heart"` <span class="clip-open" data-robot="h2" data-clips="arm_heart:heart"></span> | `make_heart_with_both_hands` | 2.5 | yes |  |
| 21 | `"right heart"` <span class="clip-open" data-robot="h2" data-clips="arm_right_heart:right heart"></span> | `make_heart_with_right_hand` | 1.5 | yes |  |
| 22 | `"reject"` <span class="clip-open" data-robot="h2" data-clips="arm_reject:reject"></span> | `refuse` | 1.4 | yes |  |
| 23 | `"right hand up"` <span class="clip-open" data-robot="h2" data-clips="arm_right_hand_up:right hand up"></span> | `right_hand_up` | 1.5 | yes |  |
| 24 | `"x-ray"` <span class="clip-open" data-robot="h2" data-clips="arm_x-ray:x-ray"></span> | `ultraman_ray` | 2.6 | yes |  |
| 25 | `"face wave"` <span class="clip-open" data-robot="h2" data-clips="arm_face_wave:face wave"></span> | `wave_under_head` | 4.1 | no |  |
| 26 | `"high wave"` <span class="clip-open" data-robot="h2" data-clips="arm_high_wave:high wave"></span> | `wave_above_head` | 7.2 | no |  |
| 27 | `"shake hand"` <span class="clip-open" data-robot="h2" data-clips="arm_shake_hand:shake hand"></span> | `shake_hand` | 1.5 | yes |  |
| 28 | `"box win left"` <span class="clip-open" data-robot="h2" data-clips="arm_box_win_left:box win left"></span> | `box_left_hand_win` | 1.5 | yes |  |
| 29 | `"box win right"` <span class="clip-open" data-robot="h2" data-clips="arm_box_win_right:box win right"></span> | `box_right_hand_win` | 1.5 | yes |  |
| 30 | `"box win both"` <span class="clip-open" data-robot="h2" data-clips="arm_box_win_both:box win both"></span> | `box_both_hand_win` | 3.0 | yes |  |
| 31 | `"right arm forward"` <span class="clip-open" data-robot="h2" data-clips="arm_right_arm_forward:right arm forward"></span> | `extend_right_arm_forward` | 1.5 | yes |  |
| 32 | `"right hand on mouth"` <span class="clip-open" data-robot="h2" data-clips="arm_right_hand_on_mouth:right hand on mouth"></span> | `right_hand_on_mouth` | 1.5 | yes |  |
| 33 | `"hand on heart"` <span class="clip-open" data-robot="h2" data-clips="arm_hand_on_heart:hand on heart"></span> | `right_hand_on_heart` | 2.1 | yes |  |
| 34 | `"hands up right"` <span class="clip-open" data-robot="h2" data-clips="arm_hands_up_right:hands up right"></span> | `both_hands_up_deviate_right` | 1.5 | yes |  |
| 35 | `"emphasize"` <span class="clip-open" data-robot="h2" data-clips="arm_emphasize:emphasize"></span> | `emphasize` | 1.8 | yes |  |
| 36 | `"forward push"` <span class="clip-open" data-robot="h2" data-clips="arm_forward_push:forward push"></span> | `forward_push` | 2.0 | yes |  |
| 37 | `"nod"` <span class="clip-open" data-robot="h2" data-clips="arm_nod:nod"></span> | `nod` | 3.5 | no | H2 only |
| 38 | `"shake head"` <span class="clip-open" data-robot="h2" data-clips="arm_shake_head:shake head"></span> | `shake_head` | 3.5 | no | H2 only |

`GetActionList()` also lists 1 (`turn_back_wave`); it plays only in G1 walking states and answers `7404` on H2. Any other id returns `7402`.

## Methods

### ExecuteAction(action_id)

Plays a preset and replies when it has finished. The client raises its timeout for this api_id to at least 10 s.

**Holding gestures** keep their final pose. While a pose is held, another gesture returns `7401`. Release it with `ExecuteAction(99)` (`ARM_ACTION_RELEASE`) or the same id again; the robot releases it by itself after 20 s.

| Code | Meaning |
|---|---|
| 0 | Gesture played |
| 7400 | Busy: another action or a teach is running |
| 7401 | Holding another pose; send 99 or the same id first |
| 7402 | Invalid action id |
| 7404 | Not in PhaseWalk (703), or the preset is limited to other states (id 1) |
| 7406 | Battery below 6 % |
| 7407 | Motor error |

### GetActionList()

```python
code, (presets, taught) = arm.GetActionList()
# presets: [{"id": 99, "name": "release_arm"}, {"id": 1, "name": "turn_back_wave", "fsm": [500, 501]},
#           {"id": 37, "name": "nod"}, {"id": 38, "name": "shake_head"}, ...]
# taught:  [{"name": "my_wave", "time": 4.2}, ...]
```

The reply is a two-element list: the presets and the taught actions (`name`, `time` = length). A preset may carry `fsm` (the only states it plays in).

### ExecuteCustomAction(action_name) / StopCustomAction()

Plays a taught action by name. The reply comes after about 0.3 s and the action plays in the background. An unknown name returns `7403`. `StopCustomAction()` stops it.

### RenameCustomAction(pre_name, new_name) / DeleteTeachAction(action_name)

Rename or delete a taught action. An unknown name returns `7403`; a `new_name` that already exists returns `7405`.

## Teaching

`StartTeach(name)` starts recording: **the arms go soft** and are moved by hand. Support them while teaching.

| Step | Call |
|---|---|
| Start | `StartTeach(name)`. Names use `[A-Za-z0-9_:-]`; an existing action with the same name is replaced. |
| Keep alive | `TeachHeartbeat()` every second. Recording ends after 10 s without a heartbeat, or after 180 s. |
| Pause / resume | `PauseTeach(True)` / `PauseTeach(False)` |
| Stop and save | `StopTeach()` (empty parameter) |

`TeachHeartbeat()` returns `7399` when no recording is running.

```python
import time

arm.StartTeach("my_wave")
for _ in range(8):                  # move the arms by hand meanwhile
    time.sleep(1)
    arm.TeachHeartbeat()
arm.StopTeach()

arm.ExecuteCustomAction("my_wave")
```

## Action state topic

`rt/arm/action/state` is published at 10 Hz **while an action, a teach or a release runs**, including while a pose is held. One idle frame follows, then the topic is silent until the next action. The payload is a JSON string:

```json
{"holding": false, "id": 17, "name": "clamp"}
```

| `id` | Meaning |
|---|---|
| preset id | That preset is playing or holding (`holding` true while the pose is held) |
| 100 | A taught action is playing |
| -1 | Teaching |
| 99 | Releasing a held pose |
| 0 | Idle (the last frame) |

### ArmActionStateMonitor

```python
ArmActionStateMonitor(connection=None)
```

| Member | Description |
|---|---|
| `Start(callback=None)` | Subscribe. `callback(state)` runs on every change with the decoded dict. Returns the monitor. |
| `Stop()` | Unsubscribe. |
| `state` | Last state dict, or `None` before the first action. Keeps the idle frame while the topic is silent. |
| `with ArmActionStateMonitor() as mon:` | `Start()` on enter, `Stop()` on exit. |

## Example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.h2.arm.h2_arm_action_api import action_map, ARM_ACTION_RELEASE
from unitree_webrtc_sdk.h2.arm.h2_arm_action_client import ArmActionStateMonitor, H2ArmActionClient
from unitree_webrtc_sdk.h2.loco.h2_loco_client import LocoClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="H2").connect()
ChannelFactoryInitialize(conn)

loco = LocoClient(); loco.Init()
arm = H2ArmActionClient(); arm.Init()
mon = ArmActionStateMonitor().Start(lambda s: print("arm:", s))

loco.PhaseWalk()                                # gestures run in 703
arm.ExecuteAction(action_map["high wave"])
arm.ExecuteAction(action_map["shake hand"])     # holds
arm.ExecuteAction(ARM_ACTION_RELEASE)

code, (presets, taught) = arm.GetActionList()
for t in taught:
    print(t["name"], t["time"])
mon.Stop()
conn.close()
```

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| 3103 | | api_id 1 or an api_id the service does not have |
| 7399 | `ARM_ACTION_ERR_COMMON` | Common error (for example a heartbeat while not teaching) |
| 7400 | `ARM_ACTION_ERR_ARMSDK_OCCUPIED` | Busy: another action or a teach is running |
| 7401 | `ARM_ACTION_ERR_ARM_HOLDING` | Holding another pose; send 99 or the same id to release (released automatically after 20 s) |
| 7402 | `ARM_ACTION_ERR_INVALID_ACTION_ID` | Invalid action id |
| 7403 | `ARM_ACTION_ERR_LOAD_ACTION_FILE` | Taught action not found |
| 7404 | `ARM_ACTION_ERR_FSM_UNAVAILABLE` | Not in PhaseWalk (703) |
| 7405 | `ARM_ACTION_ERR_ACTION_FILE_EXIST` | An action with this name already exists |
| 7406 | `ARM_ACTION_ERR_LOW_BATTERY` | Battery below 6 % |
| 7407 | `ARM_ACTION_ERR_MOTOR` | Motor error |
