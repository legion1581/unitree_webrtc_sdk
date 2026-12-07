import json
from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from .obstacles_avoid_api import *


class AsyncObstaclesAvoidClient(Client):
    """Lidar obstacle avoidance (``obstacles_avoid``). Async twin of :class:`ObstaclesAvoidClient`."""

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(OBSTACLES_AVOID_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(OBSTACLES_AVOID_API_VERSION)
        self._RegistApi(OBSTACLES_AVOID_API_ID_SWITCH_SET, 0)
        self._RegistApi(OBSTACLES_AVOID_API_ID_SWITCH_GET, 0)
        self._RegistApi(OBSTACLES_AVOID_API_ID_MOVE, 0)
        self._RegistApi(OBSTACLES_AVOID_API_ID_USE_REMOTE_COMMAND_FROM_API, 0)

    # 1001
    async def SwitchSet(self, on: bool) -> int:
        return await self._CallCode(OBSTACLES_AVOID_API_ID_SWITCH_SET, {"enable": bool(on)})

    # 1002
    async def SwitchGet(self) -> Tuple[int, Optional[bool]]:
        return await self._CallField(OBSTACLES_AVOID_API_ID_SWITCH_GET, "enable")

    # 1003 (no reply)
    def Move(self, vx: float, vy: float, vyaw: float) -> int:
        """Velocity command through the avoidance planner (send continuously)."""
        return self.__move(vx, vy, vyaw, OBSTACLES_AVOID_MOVE_MODE_VELOCITY)

    def MoveToIncrementPosition(self, vx: float, vy: float, vyaw: float) -> int:
        """Relative goal (m, m, rad) in the body frame."""
        return self.__move(vx, vy, vyaw, OBSTACLES_AVOID_MOVE_MODE_INCREMENT_POSITION)

    def MoveToAbsolutePosition(self, vx: float, vy: float, vyaw: float) -> int:
        """Absolute goal (m, m, rad) in the odometry frame."""
        return self.__move(vx, vy, vyaw, OBSTACLES_AVOID_MOVE_MODE_ABSOLUTE_POSITION)

    def __move(self, x: float, y: float, yaw: float, mode: int) -> int:
        p = {"x": float(x), "y": float(y), "yaw": float(yaw), "mode": mode}
        return self._CallNoReply(OBSTACLES_AVOID_API_ID_MOVE, json.dumps(p))

    # 1004
    async def UseRemoteCommandFromApi(self, isRemoteCommandsFromApi: bool) -> int:
        """True: the planner follows ``Move`` commands instead of the remote sticks."""
        return await self._CallCode(OBSTACLES_AVOID_API_ID_USE_REMOTE_COMMAND_FROM_API,
                                    {"is_remote_commands_from_api": bool(isRemoteCommandsFromApi)})


ObstaclesAvoidClient = make_blocking(AsyncObstaclesAvoidClient,
                                     doc="Lidar obstacle avoidance (``obstacles_avoid``), as in unitree_sdk2py.")
