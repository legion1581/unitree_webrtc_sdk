from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from .bashrunner_api import *


class AsyncBashRunnerClient(Client):
    """Run whitelisted robot scripts (``bashrunner``), as the C++ ``BashRunnerClient``.

    Returns ``(code, {"type": ..., "info": ...})``; ``code`` is the script's exit
    status. Unknown script names get no reply (client timeout, 3104).
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(BASHRUNNER_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(BASHRUNNER_API_VERSION)
        self._RegistApi(BASHRUNNER_API_ID_RUN, 0)

    async def Run(self, script: str) -> Tuple[int, Optional[dict]]:
        """Run ``"<name> [args...]"``. See ``BASHRUNNER_SCRIPTS_*`` for the whitelist;
        the ``demarcate_*`` scripts recalibrate joints/IMU and are not reversible."""
        return await self._CallJson(BASHRUNNER_API_ID_RUN, {"script": script})

    async def GetSerialNumber(self) -> Tuple[int, Optional[str]]:
        return await self.__info("get_sn.sh")

    async def GetHardwareVersion(self) -> Tuple[int, Optional[str]]:
        return await self.__info("get_hardware_version.sh")

    async def GetIpAddress(self) -> Tuple[int, Optional[dict]]:
        """``{"wlan0": ip, "wlan1": ip, "wwan0": ip}``"""
        return await self.__info("get_ip_address.sh")

    async def GetBasicServiceErrorCode(self) -> Tuple[int, Optional[str]]:
        return await self.__info("get_basic_service_error_code.sh")

    async def RunSelfTest(self) -> int:
        """Start the self test; output streams on ``rt/selftest``."""
        code, _ = await self._CallJson(BASHRUNNER_API_ID_RUN, {"script": "run_test.sh"})
        return code

    async def __info(self, script):
        code, data = await self._CallJson(BASHRUNNER_API_ID_RUN, {"script": script})
        info = data.get("info") if isinstance(data, dict) else None
        if isinstance(info, str):
            info = info.strip()
        return code, info


class AsyncAssistantRecorderClient(Client):
    """Free-text note stored on the robot (``assistant_recorder``)."""

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(ASSISTANT_RECORDER_SERVICE_NAME, connection)

    def Init(self):
        self._RegistApi(ASSISTANT_RECORDER_API_ID_READ, 0)
        self._RegistApi(ASSISTANT_RECORDER_API_ID_WRITE, 0)

    async def Read(self) -> Tuple[int, Optional[str]]:
        return await self._CallField(ASSISTANT_RECORDER_API_ID_READ, "file_content")

    async def Write(self, content: str) -> int:
        """Overwrite the note."""
        return await self._CallCode(ASSISTANT_RECORDER_API_ID_WRITE, {"write_content": content})


BashRunnerClient = make_blocking(AsyncBashRunnerClient, doc="Run whitelisted robot scripts (``bashrunner``).")
AssistantRecorderClient = make_blocking(AsyncAssistantRecorderClient,
                                        doc="Free-text note stored on the robot (``assistant_recorder``).")
