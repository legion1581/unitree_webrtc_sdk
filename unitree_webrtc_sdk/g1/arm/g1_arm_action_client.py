import json
import threading
from typing import Callable, Optional, Tuple

from ...core.channel import ChannelSubscriber, resolve_connection
from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .g1_arm_action_api import *

register_error_descriptions({
    ARM_ACTION_ERR_COMMON: "Arm action failed (arm)",
    ARM_ACTION_ERR_ARMSDK_OCCUPIED: "Arms busy: another action is running or rt/arm_sdk is in use (arm)",
    ARM_ACTION_ERR_ARM_HOLDING: "Arms are holding a pose; send 99 or the same id to release (arm)",
    ARM_ACTION_ERR_INVALID_ACTION_ID: "Invalid action id (arm)",
    ARM_ACTION_ERR_LOAD_ACTION_FILE: "Action file not found (arm)",
    ARM_ACTION_ERR_FSM_UNAVAILABLE: "Arm actions need the walking state (Start) (arm)",
    ARM_ACTION_ERR_ACTION_FILE_EXIST: "An action with this name already exists (arm)",
    ARM_ACTION_ERR_LOW_BATTERY: "Battery too low for arm actions (arm)",
    ARM_ACTION_ERR_MOTOR: "Motor error, arm actions refused (arm)",
})


class AsyncG1ArmActionClient(Client):
    """Upper-body gestures and taught actions (``arm``). Async twin of :class:`G1ArmActionClient`.

    Actions run in the walking states (:data:`ARM_ACTION_FSM_IDS`, e.g. after
    ``LocoClient.Start()``). Preset ids are in :data:`action_map`; the robot only
    offers the presets for its own arm build (:meth:`GetActionList`), others answer
    7402. Actions that hold their final pose are released with :meth:`ExecuteAction`
    (99) or the same id, or automatically after 20 s.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(ARM_ACTION_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(ARM_ACTION_API_VERSION)
        for api in (ROBOT_API_ID_ARM_ACTION_EXECUTE_ACTION, ROBOT_API_ID_ARM_ACTION_GET_ACTION_LIST,
                    ROBOT_API_ID_ARM_ACTION_EXECUTE_CUSTOM_ACTION, ROBOT_API_ID_ARM_ACTION_RENAME_CUSTOM_ACTION,
                    ROBOT_API_ID_ARM_ACTION_TEACH, ROBOT_API_ID_ARM_ACTION_PAUSE_TEACH,
                    ROBOT_API_ID_ARM_ACTION_DELETE_TEACH_ACTION, ROBOT_API_ID_ARM_ACTION_STOP_CUSTOM_ACTION):
            self._RegistApi(api, 0)
        # the reply comes when the gesture has finished (longest preset ~6 s)
        self._SetApiMinTimeout(ROBOT_API_ID_ARM_ACTION_EXECUTE_ACTION, 10.0)

    # 7106
    async def ExecuteAction(self, action_id: int) -> int:
        """Play a preset gesture; returns when it has finished."""
        return await self._CallCode(ROBOT_API_ID_ARM_ACTION_EXECUTE_ACTION, {"action_id": int(action_id)})

    # 7107
    async def GetActionList(self) -> Tuple[int, Optional[list]]:
        """``[[{"id", "name"}, ...] presets, [{"name", "time"}, ...] taught actions]``"""
        return await self._CallJson(ROBOT_API_ID_ARM_ACTION_GET_ACTION_LIST)

    # 7108
    async def ExecuteCustomAction(self, action_name: str) -> int:
        """Play a taught action in the background."""
        return await self._CallCode(ROBOT_API_ID_ARM_ACTION_EXECUTE_CUSTOM_ACTION, {"action_name": action_name})

    # 7113
    async def StopCustomAction(self) -> int:
        return await self._CallCode(ROBOT_API_ID_ARM_ACTION_STOP_CUSTOM_ACTION)

    # 7109
    async def RenameCustomAction(self, pre_name: str, new_name: str) -> int:
        return await self._CallCode(ROBOT_API_ID_ARM_ACTION_RENAME_CUSTOM_ACTION,
                                    {"pre_name": pre_name, "new_name": new_name})

    # 7112
    async def DeleteTeachAction(self, action_name: str) -> int:
        return await self._CallCode(ROBOT_API_ID_ARM_ACTION_DELETE_TEACH_ACTION, {"action_name": action_name})

    # 7110
    async def StartTeach(self, action_name: str) -> int:
        """Start recording a taught action: the arms go soft and are moved by hand.

        Call :meth:`TeachHeartbeat` every second (recording ends after 10 s
        without one, or after 180 s), then :meth:`StopTeach` to save. Names use
        ``[A-Za-z0-9_:-]``; an existing action with the same name is replaced.
        Support the arms while teaching.
        """
        return await self._CallCode(ROBOT_API_ID_ARM_ACTION_TEACH, {"action_name": action_name})

    async def TeachHeartbeat(self) -> int:
        return await self._CallCode(ROBOT_API_ID_ARM_ACTION_TEACH, {"heartbeat": True})

    async def StopTeach(self) -> int:
        """Stop recording and save."""
        code, _ = await self._Call(ROBOT_API_ID_ARM_ACTION_TEACH, "")
        return code

    # 7111
    async def PauseTeach(self, pause: bool = True) -> int:
        return await self._CallCode(ROBOT_API_ID_ARM_ACTION_PAUSE_TEACH, {"pause": bool(pause)})


G1ArmActionClient = make_blocking(AsyncG1ArmActionClient, doc="Upper-body gestures and taught actions (``arm``).")


class ArmActionStateMonitor:
    """Live ``rt/arm/action/state``: ``{"holding", "id", "name"}``.

    Frames come at 10 Hz while an action, a teach or a release runs (a held pose
    counts). ``id`` is the preset id, 100 while a taught action plays, -1 while
    teaching, 99 while releasing. One idle frame (``id`` 0) follows, then nothing:
    ``state`` keeps the last frame.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        self._connection = connection
        self._sub: Optional[ChannelSubscriber] = None
        self._callback: Optional[Callable[[dict], None]] = None
        self._lock = threading.Lock()
        self.state: Optional[dict] = None

    def Start(self, callback: Optional[Callable[[dict], None]] = None) -> "ArmActionStateMonitor":
        """``callback(state)`` on every change."""
        self._callback = callback
        self._sub = ChannelSubscriber(ARM_ACTION_STATE_TOPIC, connection=resolve_connection(self._connection))
        self._sub.Init(self._on_msg)
        return self

    def Stop(self) -> None:
        if self._sub is not None:
            self._sub.Close()
            self._sub = None

    def _on_msg(self, msg) -> None:
        state = json.loads(msg) if isinstance(msg, str) else dict(msg)
        with self._lock:
            changed = state != self.state
            self.state = state
        if changed and self._callback:
            self._callback(state)

    def __enter__(self):
        return self.Start() if self._sub is None else self

    def __exit__(self, *exc):
        self.Stop()
