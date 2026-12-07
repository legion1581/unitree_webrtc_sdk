from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking

FOURG_SERVICE_NAME = "fourg_agent"
FOURG_API_ID_SET_SWITCH = 1001
FOURG_API_ID_GET_SWITCH = 1002


class AsyncFourGClient(Client):
    """4G modem switch (``fourg_agent``)."""

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(FOURG_SERVICE_NAME, connection)

    def Init(self):
        self._RegistApi(FOURG_API_ID_SET_SWITCH, 0)
        self._RegistApi(FOURG_API_ID_GET_SWITCH, 0)

    async def SetSwitch(self, enable: bool) -> int:
        return await self._CallCode(FOURG_API_ID_SET_SWITCH, {"enable": int(bool(enable))})

    async def GetSwitch(self) -> Tuple[int, Optional[bool]]:
        code, v = await self._CallField(FOURG_API_ID_GET_SWITCH, "enable")
        return code, None if v is None else bool(v)


FourGClient = make_blocking(AsyncFourGClient, doc="4G modem switch (``fourg_agent``).")
