from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking

RM_CON_SERVICE_NAME = "rm_con"
RM_CON_API_ID_GET = 1001
RM_CON_API_ID_SET = 1002
RM_CON_OFF = 1
RM_CON_ON = 2


class AsyncRemoteConnectionClient(Client):
    """Cloud/remote access switch (``rm_con``, answered by the WebRTC bridge itself).

    Off hides the robot from the app's remote (STA-T) mode; LAN access is unaffected.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(RM_CON_SERVICE_NAME, connection)

    def Init(self):
        self._RegistApi(RM_CON_API_ID_GET, 0)
        self._RegistApi(RM_CON_API_ID_SET, 0)

    async def GetEnabled(self) -> Tuple[int, Optional[bool]]:
        code, v = await self._CallField(RM_CON_API_ID_GET, "enable_status")
        return code, None if v is None else v == RM_CON_ON

    async def SetEnabled(self, enable: bool) -> int:
        return await self._CallCode(RM_CON_API_ID_SET, {"enable_status": RM_CON_ON if enable else RM_CON_OFF})


RemoteConnectionClient = make_blocking(AsyncRemoteConnectionClient,
                                       doc="Cloud/remote access switch (``rm_con``).")
