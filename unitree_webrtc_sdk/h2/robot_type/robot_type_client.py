from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking

ROBOT_TYPE_SERVICE_NAME = "robot_type_service"
ROBOT_TYPE_API_VERSION = "1.0.0"
ROBOT_TYPE_API_ID_GET_ROBOT_TYPE = 1001


class AsyncRobotTypeClient(Client):
    """Robot body variant (``robot_type_service``). Async twin of :class:`RobotTypeClient`.
    Read-only: the setters of this service rewrite the motor configuration and are not exposed."""

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(ROBOT_TYPE_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(ROBOT_TYPE_API_VERSION)
        self._RegistApi(ROBOT_TYPE_API_ID_GET_ROBOT_TYPE, 0)

    # 1001
    async def GetRobotType(self) -> Tuple[int, Optional[str]]:
        """Body variant id as a string (``"1"`` = full joint set)."""
        return await self._CallField(ROBOT_TYPE_API_ID_GET_ROBOT_TYPE, "robot_type", {"version": ""})


RobotTypeClient = make_blocking(AsyncRobotTypeClient, doc="Robot body variant (``robot_type_service``).")
