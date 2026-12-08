import json
from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .sport_api import *

register_error_descriptions({
    SPORT_ERR_SERVER_OVERTIME: "Motion did not finish in time (sport)",
    SPORT_ERR_SERVER_NOT_INITIALIZED: "Controller not initialised (sport)",
    SPORT_ERR_REFUSED: "Refused in the current motion state (sport)",
})


class AsyncSportClient(Client):
    """As2 high-level motion (``sport``). Async twin of :class:`SportClient`.

    Every method returns the RPC code (0 = accepted, -1 = not allowed in the
    current state); :meth:`GetState` returns ``(code, dict)``. Stand-up / lie-down,
    recovery and the gestures (Greeting, Dance1, FrontJump, ...) reply when the motion
    has finished and then return to the walking stand on their own. The current FSM
    id is published on ``rt/sportmodestate`` (``mode``);
    :class:`~unitree_webrtc_sdk.as2.sport.sport_state.SportStateMonitor` follows it.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(SPORT_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(SPORT_API_VERSION)
        for name, value in globals().items():
            if name.startswith("SPORT_API_ID_") and isinstance(value, int):
                # StopMove / Damp jump the queue so they can interrupt a running gesture
                self._RegistApi(value, 1 if value in (SPORT_API_ID_STOPMOVE, SPORT_API_ID_DAMP) else 0)
        for api, seconds in SPORT_API_DURATION.items():
            self._SetApiMinTimeout(api, seconds + 3.0)

    async def __enter(self, api: int, enter: bool) -> int:
        return await self._CallCode(api, {"data": 1 if enter else 0})

    # ------------------------------------------------------------- basic states
    # 1001
    async def Damp(self) -> int:
        """Motors passive: the robot drops. Highest priority; use to stop in an emergency."""
        return await self._CallCode(SPORT_API_ID_DAMP)

    # 1002
    async def BalanceStand(self) -> int:
        """Back to NORMAL_WALK (from stand-up, the run / climb gait, body height or Euler control)."""
        return await self._CallCode(SPORT_API_ID_BALANCESTAND)

    # 1003
    async def StopMove(self) -> int:
        """Stop walking (keeps the current state; does not stop a gesture, use :meth:`Damp`)."""
        return await self._CallCode(SPORT_API_ID_STOPMOVE)

    # 1004
    async def StandUp(self) -> int:
        """Stand at normal height with locked joints (from lying down). Replies after ~3 s."""
        return await self._CallCode(SPORT_API_ID_STANDUP)

    # 1005
    async def StandDown(self) -> int:
        """Lie down with locked joints."""
        return await self._CallCode(SPORT_API_ID_STANDDOWN)

    # 1006
    async def RecoveryStand(self) -> int:
        """Get up from lying or damped (also on the back) into NORMAL_WALK. Refused (-1) while standing."""
        return await self._CallCode(SPORT_API_ID_RECOVERYSTAND)

    # ------------------------------------------------------------------ walking
    # 1008 (sent without waiting for the reply)
    def Move(self, vx: float, vy: float, vyaw: float) -> int:
        """Velocity command (m/s, m/s, rad/s) in the body frame.

        Each command lasts about 1 s: re-send continuously (10 Hz or more) for
        steady walking. Limits: ``|vx| <= 3.5``, ``|vy| <= 0.5``, ``|vyaw| <= 2.5``.
        """
        p = {"x": float(vx), "y": float(vy), "z": float(vyaw)}
        return self._CallNoReply(SPORT_API_ID_MOVE, json.dumps(p))

    # 1011
    async def SwitchGait(self, gait: int) -> int:
        """0 = walk, 1 = run, 2 = climb (:data:`AS2_GAIT_WALK` ...). From a walking gait."""
        return await self._CallCode(SPORT_API_ID_SWITCHGAIT, {"data": int(gait)})

    # 1015
    async def SpeedLevel(self, level: int) -> int:
        """0 = low speed range, 1 = high speed range."""
        return await self._CallCode(SPORT_API_ID_SPEEDLEVEL, {"data": int(level)})

    # 1013
    async def BodyHeight(self, height: float) -> int:
        """Standing body height in metres (0.3 .. 0.5). Holds the pose; :meth:`BalanceStand` ends it."""
        return await self._CallCode(SPORT_API_ID_BODYHEIGHT, {"data": float(height)})

    # 1007
    async def Euler(self, roll: float, pitch: float, yaw: float) -> int:
        """Body attitude while standing (rad, each within +-0.6). :meth:`BalanceStand` ends it."""
        return await self._CallCode(SPORT_API_ID_EULER, {"x": float(roll), "y": float(pitch), "z": float(yaw)})

    # ------------------------------------------------------------ special gaits
    # 1016
    async def LeftSideGait(self, enter: bool = True) -> int:
        """Walk on the left side (``enter=False`` returns to the walking stand)."""
        return await self.__enter(SPORT_API_ID_LEFTSIDEGAIT, enter)

    # 1017
    async def RightSideGait(self, enter: bool = True) -> int:
        return await self.__enter(SPORT_API_ID_RIGHTSIDEGAIT, enter)

    # 1018
    async def HandStand(self, enter: bool = True) -> int:
        """Stand (and walk) on the front legs."""
        return await self.__enter(SPORT_API_ID_HANDSTAND, enter)

    # 1019
    async def BipedStand(self, enter: bool = True) -> int:
        """Stand (and walk) on the hind legs."""
        return await self.__enter(SPORT_API_ID_BIPEDSTAND, enter)

    # 1029
    async def Sit(self, enter: bool = True) -> int:
        """Sit down (``enter=False`` stands up again)."""
        return await self.__enter(SPORT_API_ID_SIT, enter)

    # --------------------------------------------------------------- gestures
    # 1022
    async def Greeting(self) -> int:
        return await self._CallCode(SPORT_API_ID_GREETING)

    # 1023
    async def Heart(self) -> int:
        return await self._CallCode(SPORT_API_ID_HEART)

    # 1024
    async def Content(self) -> int:
        return await self._CallCode(SPORT_API_ID_CONTENT)

    # 1025
    async def Dance1(self) -> int:
        """Dance, about 19 s."""
        return await self._CallCode(SPORT_API_ID_DANCE1)

    # 1026
    async def Dance2(self) -> int:
        """Dance, about 39 s."""
        return await self._CallCode(SPORT_API_ID_DANCE2)

    # 1027
    async def HandShake(self) -> int:
        return await self._CallCode(SPORT_API_ID_HANDSHAKE)

    # 1028
    async def Stretch(self) -> int:
        return await self._CallCode(SPORT_API_ID_STRETCH)

    # 1030
    async def FrontJump(self) -> int:
        return await self._CallCode(SPORT_API_ID_FRONTJUMP)

    # 1031
    async def PushUp(self) -> int:
        return await self._CallCode(SPORT_API_ID_PUSHUP)

    # 1032
    async def UpJump(self) -> int:
        """Jump straight up."""
        return await self._CallCode(SPORT_API_ID_UPJUMP)

    # ------------------------------------------------------------------ settings
    # 1034
    async def GetState(self) -> Tuple[int, Optional[dict]]:
        """FSM id and name, speed level, auto-recovery switch and action status.

        Example: ``{"fsm_id": "3", "fsm_name": "NORMAL_WALK", "speed_level": "1",
        "auto_recovery_switch": "1", "process_state": "0"}`` (all values are strings).
        """
        code, data = await self._Call(SPORT_API_ID_GETSTATE, "{}")
        if code != 0:
            return code, None
        try:
            return code, json.loads(data)
        except (TypeError, ValueError):
            return code, None

    # 1040
    async def SetAutoRecover(self, enabled: bool) -> int:
        """Get up automatically after a fall (on by default). Turn off with a payload mounted."""
        return await self._CallCode(SPORT_API_ID_SETAUTORECOVER, {"data": 1 if enabled else 0})

    async def SetAutoRecovery(self, enabled: bool) -> int:
        return await self.SetAutoRecover(enabled)

    # 1041
    async def SwitchJoystick(self, enabled: bool) -> int:
        """Let the remote's sticks drive the robot (``False`` ignores them)."""
        return await self._CallCode(SPORT_API_ID_SWITCHJOYSTICK, {"data": 1 if enabled else 0})


SportClient = make_blocking(AsyncSportClient, doc="As2 high-level motion (``sport``).")
