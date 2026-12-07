from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from .video_api import *


class AsyncVideoClient(Client):
    """Front camera snapshots (``videohub``). Async twin of :class:`VideoClient`."""

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(VIDEO_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(VIDEO_API_VERSION)
        self._RegistApi(VIDEO_API_ID_GETIMAGESAMPLE, 0)

    # 1001
    async def GetImageSample(self) -> Tuple[int, Optional[bytes]]:
        """Grab one JPEG frame. Returns ``(code, jpeg_bytes)``."""
        return await self._CallBinary(VIDEO_API_ID_GETIMAGESAMPLE, [])


VideoClient = make_blocking(AsyncVideoClient, doc="Front camera snapshots (``videohub``), as in unitree_sdk2py.")
