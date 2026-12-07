import json
from typing import Any, Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking

PET_SERVICE_NAME = "pet"
PET_API_ID_GET_BACKGROUND = 1001
PET_API_ID_GET_ROLE_LIST = 1002
PET_API_ID_GET_CHARACTER_LIST = 1003
PET_API_ID_SET_ROLE = 1004
PET_API_ID_GET_ROLE = 1005
PET_API_ID_SET_SWITCH = 1006
PET_API_ID_GET_SWITCH = 1007
PET_API_ID_AUDIO_REQUEST = 1008
PET_API_ID_DEFINE_ROLE = 1009
PET_FEEDBACK_TOPIC = "rt/pet/flowfeedback"

PET_ERR_FAILED = 1   # the service reports failure in data.status; mapped to this code


class AsyncPetClient(Client):
    """AI pet / role-play assistant (``pet``, pet_go; needs the cloud).

    The service always answers code 0 and reports ``{"status": "success"|"failed"}``
    in the payload; this client maps ``failed`` to code ``PET_ERR_FAILED`` and
    returns ``(code, data)``.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(PET_SERVICE_NAME, connection)

    def Init(self):
        for api in range(PET_API_ID_GET_BACKGROUND, PET_API_ID_DEFINE_ROLE + 1):
            self._RegistApi(api, 0)

    async def __call(self, api: int, param: Any = None) -> Tuple[int, Any]:
        code, reply = await self._CallJson(api, param)
        if code != 0:
            return code, None
        if isinstance(reply, dict) and "status" in reply:
            if reply.get("status") != "success":
                return PET_ERR_FAILED, reply.get("desc")
            return 0, reply.get("data")
        return 0, reply

    async def GetBackground(self) -> Tuple[int, Optional[str]]:
        """Base64 JPEG of the pet's environment."""
        return await self.__call(PET_API_ID_GET_BACKGROUND)

    async def GetRoleList(self) -> Tuple[int, Optional[list]]:
        return await self.__call(PET_API_ID_GET_ROLE_LIST)

    async def GetCharacterList(self) -> Tuple[int, Optional[list]]:
        return await self.__call(PET_API_ID_GET_CHARACTER_LIST)

    async def SetRole(self, role_uid: str, role: str) -> int:
        return (await self.__call(PET_API_ID_SET_ROLE, {"role_uid": role_uid, "role": role}))[0]

    async def GetRole(self) -> Tuple[int, Optional[dict]]:
        return await self.__call(PET_API_ID_GET_ROLE)

    async def SetSwitch(self, enable: bool, token: str = "") -> int:
        """Turning on checks the cloud balance with the account ``token``."""
        return (await self.__call(PET_API_ID_SET_SWITCH, {"enable": int(bool(enable)), "token": token}))[0]

    async def GetSwitch(self, lang: Optional[str] = None) -> Tuple[int, Optional[bool]]:
        """``lang`` ("chinese"/"english") also SETS the pet language."""
        code, data = await self.__call(PET_API_ID_GET_SWITCH, {"lang": lang} if lang else {})
        return code, (bool(data.get("enable")) if isinstance(data, dict) else None)

    async def Say(self, content: str) -> int:
        """Queue ``content`` as if the user had said it."""
        return (await self.__call(PET_API_ID_AUDIO_REQUEST, {"content": content}))[0]

    async def DefineRole(self, cmd: str, data: dict) -> int:
        """``cmd`` = "add" | "del" | "modify"; ``data`` = {"uid", "name", "lifestyle", "user_example", ...}."""
        return (await self.__call(PET_API_ID_DEFINE_ROLE, {"cmd": cmd, "data": data}))[0]


PetClient = make_blocking(AsyncPetClient, doc="AI pet / role-play assistant (``pet``).")
