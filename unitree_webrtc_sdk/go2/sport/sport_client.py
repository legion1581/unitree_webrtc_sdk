import json
from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .sport_api import *

register_error_descriptions({
    SPORT_ERR_CLIENT_POINT_PATH: "Invalid path point (sport)",
    SPORT_ERR_SERVER_OVERTIME: "Motion did not finish in time (sport)",
    SPORT_ERR_SERVER_NOT_INIT: "Sport server not initialised (sport)",
    SPORT_ERR_SERVER_NOT_INITIALIZED: "Controller not initialised (sport)",
    SPORT_ERR_SERVER_POSTURE: "Posture check failed: level the body / reset height first (sport)",
    SPORT_ERR_REFUSED: "Refused in the current motion state (sport)",
    SPORT_ERR_MODULE_SWITCH: "Cannot switch motion module now, e.g. during hand/back stand (sport)",
    SPORT_ERR_PRECONDITION: "Precondition failed (sport)",
})

"""
" SPORT_PATH_POINT_SIZE
"""
SPORT_PATH_POINT_SIZE = 30


class PathPoint:
    def __init__(self, timeFromStart: float, x: float, y: float, yaw: float, vx: float, vy: float, vyaw: float):
        self.timeFromStart = timeFromStart
        self.x = x
        self.y = y
        self.yaw = yaw
        self.vx = vx
        self.vy = vy
        self.vyaw = vyaw


_FLAG_APIS = (SPORT_API_ID_CONTINUOUSGAIT, SPORT_API_ID_SWITCHJOYSTICK, SPORT_API_ID_POSE)


class AsyncSportClient(Client):
    """Go2 high-level motion (``sport``, MCF). Async twin of :class:`SportClient`.

    Every method returns the RPC code (0 = accepted); getters
    return ``(code, value)``. Gestures (Hello, Stretch, Dance1, ...) return when the
    motion has finished; :meth:`StopMove` interrupts them. Flips return at once and
    run afterwards. The current mode is published on ``rt/sportmodestate``;
    :class:`~unitree_webrtc_sdk.go2.sport.sport_state.SportModeMonitor` decodes it.
    """

    def __init__(self, connection: Optional[RobotConnection] = None, enableLease: bool = False):
        super().__init__(SPORT_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(SPORT_API_VERSION)
        for name, value in globals().items():
            if name.startswith("SPORT_API_ID_") and isinstance(value, int):
                # StopMove / Damp jump the queue so they can interrupt a running gesture
                self._RegistApi(value, 1 if value in (SPORT_API_ID_STOPMOVE, SPORT_API_ID_DAMP) else 0)
        for api, seconds in SPORT_API_DURATION.items():
            self._SetApiMinTimeout(api, seconds + 2.0)

    async def __flag(self, api: int, flag: bool) -> int:
        return await self._CallCode(api, {"data": bool(flag)})

    # 1001
    async def Damp(self) -> int:
        """Motors passive: the robot drops. Use to stop in an emergency."""
        return await self._CallCode(SPORT_API_ID_DAMP)

    # 1002
    async def BalanceStand(self) -> int:
        return await self._CallCode(SPORT_API_ID_BALANCESTAND)

    # 1003
    async def StopMove(self) -> int:
        """Stop walking / cancel a gesture and return to the default walking mode."""
        return await self._CallCode(SPORT_API_ID_STOPMOVE)

    # 1004
    async def StandUp(self) -> int:
        """Stand with locked joints (from lying down)."""
        return await self._CallCode(SPORT_API_ID_STANDUP)

    # 1005
    async def StandDown(self) -> int:
        """Lie down."""
        return await self._CallCode(SPORT_API_ID_STANDDOWN)

    # 1006
    async def RecoveryStand(self) -> int:
        """Get up from lying / fallen (also flipped onto the back) into the walking stand."""
        return await self._CallCode(SPORT_API_ID_RECOVERYSTAND)

    # 1007
    async def Euler(self, roll: float, pitch: float, yaw: float) -> int:
        """Body attitude (rad) while standing in pose / balance stand."""
        return await self._CallCode(SPORT_API_ID_EULER, {"x": float(roll), "y": float(pitch), "z": float(yaw)})

    # 1008 (no reply)
    def Move(self, vx: float, vy: float, vyaw: float) -> int:
        """Velocity command (m/s, m/s, rad/s). Re-send continuously (~20 Hz or more)."""
        p = {"x": float(vx), "y": float(vy), "z": float(vyaw)}
        return self._CallNoReply(SPORT_API_ID_MOVE, json.dumps(p))

    # 1009
    async def Sit(self) -> int:
        return await self._CallCode(SPORT_API_ID_SIT)

    # 1010
    async def RiseSit(self) -> int:
        return await self._CallCode(SPORT_API_ID_RISESIT)

    # 1015
    async def SpeedLevel(self, level: int) -> int:
        """Walking speed range: 1 = fast, -1 = slow (other values are refused)."""
        return await self._CallCode(SPORT_API_ID_SPEEDLEVEL, {"data": int(level)})

    # 1026 (extension)
    async def GetSpeedLevel(self) -> Tuple[int, Optional[int]]:
        return await self._CallField(SPORT_API_ID_GETSPEEDLEVEL, "data")

    # 1016
    async def Hello(self) -> int:
        return await self._CallCode(SPORT_API_ID_HELLO)

    # 1017
    async def Stretch(self) -> int:
        return await self._CallCode(SPORT_API_ID_STRETCH)

    # 1019 (extension)
    async def ContinuousGait(self, flag: bool) -> int:
        return await self.__flag(SPORT_API_ID_CONTINUOUSGAIT, flag)

    # 1020
    async def Content(self) -> int:
        return await self._CallCode(SPORT_API_ID_CONTENT)

    # 1022
    async def Dance1(self) -> int:
        """Dance, about 18 s. mcf stops waiting at about 18 s and can answer 4201 while
        the dance is still finishing; the motion itself is not cancelled."""
        return await self._CallCode(SPORT_API_ID_DANCE1)

    # 1023
    async def Dance2(self) -> int:
        """Long dance. mcf stops waiting after 40 s and may answer 4201 while the
        dance is still finishing; the motion itself is not cancelled."""
        return await self._CallCode(SPORT_API_ID_DANCE2)

    # 1027
    async def SwitchJoystick(self, on: bool) -> int:
        """False: ignore the physical remote's sticks."""
        return await self.__flag(SPORT_API_ID_SWITCHJOYSTICK, on)

    # 1028
    async def Pose(self, flag: bool) -> int:
        """Enter pose mode (body attitude via :meth:`Euler`). On mcf the flag is
        ignored and pose is always entered; leave with :meth:`StopMove`."""
        return await self.__flag(SPORT_API_ID_POSE, flag)

    # 1029
    async def Scrape(self) -> int:
        return await self._CallCode(SPORT_API_ID_SCRAPE)

    # 1030
    async def FrontFlip(self) -> int:
        """Returns immediately; the flip takes ~3 s. Gated (see SPORT_API_IDS_TRICK_GATED)."""
        return await self._CallCode(SPORT_API_ID_FRONTFLIP)

    # 1031
    async def FrontJump(self) -> int:
        return await self._CallCode(SPORT_API_ID_FRONTJUMP)

    # 1032
    async def FrontPounce(self) -> int:
        return await self._CallCode(SPORT_API_ID_FRONTPOUNCE)

    # 1034 (extension)
    async def GetState(self, keys: Optional[list] = None) -> Tuple[int, Optional[dict]]:
        """Legacy query; mcf answers 0 with no data. Subscribe to ``rt/sportmodestate`` instead."""
        return await self._CallJson(SPORT_API_ID_GETSTATE, list(keys or []))

    # 1036
    async def Heart(self) -> int:
        return await self._CallCode(SPORT_API_ID_HEART)

    # 2041
    async def LeftFlip(self) -> int:
        """Returns immediately; the flip takes ~3 s. Gated (see SPORT_API_IDS_TRICK_GATED)."""
        return await self._CallCode(SPORT_API_ID_LEFTFLIP)

    # 2043
    async def BackFlip(self) -> int:
        """Returns immediately; the flip takes ~3 s. Gated (see SPORT_API_IDS_TRICK_GATED)."""
        return await self._CallCode(SPORT_API_ID_BACKFLIP)

    # 2044
    async def HandStand(self, flag: bool) -> int:
        return await self.__flag(SPORT_API_ID_HANDSTAND, flag)

    # 2045
    async def FreeWalk(self) -> int:
        """Default AI walking mode."""
        return await self._CallCode(SPORT_API_ID_FREEWALK)

    # 2046
    async def FreeBound(self, flag: bool) -> int:
        return await self.__flag(SPORT_API_ID_FREEBOUND, flag)

    # 2047
    async def FreeJump(self, flag: bool) -> int:
        return await self.__flag(SPORT_API_ID_FREEJUMP, flag)

    # 2048
    async def FreeAvoid(self, flag: bool) -> int:
        return await self.__flag(SPORT_API_ID_FREEAVOID, flag)

    # 2049
    async def ClassicWalk(self, flag: bool) -> int:
        return await self.__flag(SPORT_API_ID_CLASSICWALK, flag)

    # 2050
    async def WalkUpright(self, flag: bool) -> int:
        """Stand and walk on the hind legs ("BackStand")."""
        return await self.__flag(SPORT_API_ID_WALKUPRIGHT, flag)

    # 2051
    async def CrossStep(self, flag: bool) -> int:
        return await self.__flag(SPORT_API_ID_CROSSSTEP, flag)

    # 1061
    async def StaticWalk(self) -> int:
        return await self._CallCode(SPORT_API_ID_STATICWALK)

    # 1062
    async def TrotRun(self) -> int:
        return await self._CallCode(SPORT_API_ID_TROTRUN)

    # 1063
    async def EconomicGait(self) -> int:
        return await self._CallCode(SPORT_API_ID_ECONOMICGAIT)

    # 2054
    async def AutoRecoverySet(self, enabled: bool) -> int:
        return await self.__flag(SPORT_API_ID_AUTORECOVERY_SET, enabled)

    # 2055
    async def AutoRecoveryGet(self) -> Tuple[int, Optional[bool]]:
        return await self._CallField(SPORT_API_ID_AUTORECOVERY_GET, "data")

    # C++ SDK spellings
    async def AutoRecoverSet(self, flag: bool) -> int:
        return await self.__flag(SPORT_API_ID_AUTORECOVERY_SET, flag)

    async def AutoRecoverGet(self) -> Tuple[int, Optional[bool]]:
        return await self._CallField(SPORT_API_ID_AUTORECOVERY_GET, "data")

    # 2056 (extension)
    async def ForceFollow(self, flag: bool) -> int:
        """Leash mode: the robot follows when pulled ("LeadFollow" in the app)."""
        return await self.__flag(SPORT_API_ID_FORCEFOLLOW, flag)

    async def LeadFollow(self, flag: bool) -> int:
        return await self.__flag(SPORT_API_ID_FORCEFOLLOW, flag)

    # 2058
    async def SwitchAvoidMode(self) -> int:
        """Enable obstacle avoidance inside the AI walking modes (no toggle-off on mcf)."""
        return await self._CallCode(SPORT_API_ID_SWITCHAVOIDMODE)

    # 2059 (extension)
    async def RageMode(self, flag: bool) -> int:
        """Aggressive fast-walk mode, driven by the remote's sticks (Move is refused in it)."""
        return await self.__flag(SPORT_API_ID_RAGEMODE, flag)


SportClient = make_blocking(AsyncSportClient, doc="Go2 high-level motion (``sport``).")
