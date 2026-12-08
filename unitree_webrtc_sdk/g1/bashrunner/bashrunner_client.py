from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...go2.bashrunner.bashrunner_api import BASHRUNNER_API_ID_RUN, BASHRUNNER_API_VERSION, BASHRUNNER_SERVICE_NAME
from ...rpc.client import Client, make_blocking

# read-only information commands
BASHRUNNER_SCRIPTS_INFO = (
    "get_sn.sh", "get_hardware_version.sh", "get_machine_type.sh", "get_rfcode.sh",
    "get_rfpower.sh", "get_software_version.sh", "get_ip_address.sh",
)
BASHRUNNER_SELFTEST_TOPIC = "rt/selftest"

# return codes besides the command's own exit code
BASHRUNNER_ERR_BAD_REQUEST = 400     # bad JSON, missing "script", too many arguments
BASHRUNNER_ERR_UNSAFE = 403          # argument refused
BASHRUNNER_ERR_UNKNOWN_COMMAND = 404
BASHRUNNER_ERR_TIMEOUT = 124         # the command ran longer than 15 s


class AsyncBashRunnerClient(Client):
    """Robot information commands (``bashrunner``). Async twin of :class:`BashRunnerClient`.

    The robot runs only the commands of a fixed list; unknown names return 404. Only
    the read-only ones in :data:`BASHRUNNER_SCRIPTS_INFO` are exposed: the others
    recalibrate joints, IMU and the remote.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(BASHRUNNER_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(BASHRUNNER_API_VERSION)
        self._RegistApi(BASHRUNNER_API_ID_RUN, 0)

    async def GetSerialNumber(self) -> Tuple[int, Optional[str]]:
        return await self.__info("get_sn.sh")

    async def GetSoftwareVersion(self) -> Tuple[int, Optional[str]]:
        """Firmware package version."""
        return await self.__info("get_software_version.sh")

    async def GetHardwareVersion(self) -> Tuple[int, Optional[str]]:
        return await self.__info("get_hardware_version.sh")

    async def GetMachineType(self) -> Tuple[int, Optional[str]]:
        return await self.__info("get_machine_type.sh")

    async def GetRfCode(self) -> Tuple[int, Optional[str]]:
        """Paired remote id."""
        return await self.__info("get_rfcode.sh")

    async def GetRfPower(self) -> Tuple[int, Optional[str]]:
        return await self.__info("get_rfpower.sh")

    async def GetIpAddress(self) -> Tuple[int, Optional[dict]]:
        """``{"wlan0": ip, "wlan1": ip}``"""
        return await self.__info("get_ip_address.sh")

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


BashRunnerClient = make_blocking(AsyncBashRunnerClient, doc="Robot information commands (``bashrunner``).")
