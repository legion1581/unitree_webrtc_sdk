import json
from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from .programming_actuator_api import *

_CHUNK = 16384


class AsyncProgrammingActuatorClient(Client):
    """App "graphical programming" runner (``programming_actuator``).

    Uploaded programs are restricted Python run on the robot when the bound
    remote hotkey is pressed. The robot validates on the last chunk and stays
    silent (code 0) when it rejects: program_uuid must be 10 digits and the
    source must avoid blacklisted keywords (``import``, ``open``, ``exec``...).
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(PROGRAMMING_ACTUATOR_SERVICE_NAME, connection)

    def Init(self):
        self._RegistApi(PROGRAMMING_ACTUATOR_API_ID_GET_HOTKEY_LIST, 0)
        self._RegistApi(PROGRAMMING_ACTUATOR_API_ID_UPLOAD_PROGRAM, 0)

    async def GetHotkeyList(self) -> Tuple[int, Optional[list]]:
        """``[{"hotkey": "L1+Y", "program_uuid": "" | "<10 digits>"}, ...]``"""
        return await self._CallField(PROGRAMMING_ACTUATOR_API_ID_GET_HOTKEY_LIST, "hotkey_lists")

    async def UploadProgram(self, program_uuid: str, source: str, hotkey: str) -> int:
        """Upload ``source`` and bind it to ``hotkey``; ``program_uuid=""`` unbinds."""
        chunks = [source[i:i + _CHUNK] for i in range(0, len(source), _CHUNK)] or [""]
        for index, chunk in enumerate(chunks, 1):
            p = {"program_content": {"chunk_index": index, "total_chunk_num": len(chunks), "chunk_content": chunk},
                 "program_uuid": program_uuid, "bind_hotkey": hotkey}
            code, _ = await self._Call(PROGRAMMING_ACTUATOR_API_ID_UPLOAD_PROGRAM, json.dumps(p))
            if code != 0:
                return code
        return 0


ProgrammingActuatorClient = make_blocking(AsyncProgrammingActuatorClient,
                                          doc="App graphical-programming runner (``programming_actuator``).")
