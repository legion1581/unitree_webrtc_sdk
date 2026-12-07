from dataclasses import dataclass
from typing import Callable, Optional, Tuple

from ...core.channel import ChannelSubscriber
from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .config_api import *

register_error_descriptions({
    CONFIG_ERR_NOT_FOUND: "Config entry not found (config)",
    CONFIG_ERR_NAME_INVALID: "Invalid config name: 1..64 chars of [A-Za-z0-9._-] (config)",
    CONFIG_ERR_TOO_LONG: "Config name or content too long, content max 8192 bytes (config)",
    CONFIG_ERR_LOCK: "Config lock failed (config)",
})


@dataclass
class ConfigMeta:
    name: str = None
    lastModified: str = None
    size: int = None
    epoch: int = None


class AsyncConfigClient(Client):
    """Robot key/value configuration store (``config``), as the C++ ``ConfigClient``."""

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(CONFIG_SERVICE_NAME, connection)
        self.__subscriber: Optional[ChannelSubscriber] = None
        self.__callbacks = {}

    def Init(self):
        self._SetApiVerson(CONFIG_API_VERSION)
        for api in (CONFIG_API_ID_SET, CONFIG_API_ID_GET, CONFIG_API_ID_DEL, CONFIG_API_ID_META):
            self._RegistApi(api, 0)

    # 1001
    async def Set(self, name: str, content: str) -> int:
        return await self._CallCode(CONFIG_API_ID_SET, {"name": name, "content": content})

    # 1002
    async def Get(self, name: str) -> Tuple[int, Optional[str]]:
        return await self._CallField(CONFIG_API_ID_GET, "content", {"name": name})

    # 1003
    async def Del(self, name: str) -> int:
        return await self._CallCode(CONFIG_API_ID_DEL, {"name": name})

    # 1004
    async def Meta(self, name: str) -> Tuple[int, Optional[ConfigMeta]]:
        code, meta = await self._CallField(CONFIG_API_ID_META, "meta", {"name": name})
        if code != 0 or not isinstance(meta, dict):
            return code, None
        return code, ConfigMeta(meta.get("name"), meta.get("lastModified"), meta.get("size"), meta.get("epoch"))

    def SubscribeChangeStatus(self, name: str, callback: Callable[[str, str], None]) -> None:
        """Call ``callback(name, content)`` when entry ``name`` changes (via ``rt/config_change_status``)."""
        self.__callbacks[name] = callback
        if self.__subscriber is None:
            self.__subscriber = ChannelSubscriber(CONFIG_CHANGE_STATUS_TOPIC, connection=self.connection)
            self.__subscriber.Init(self.__on_change)

    def __on_change(self, msg):
        data = msg.get("data") if isinstance(msg, dict) and "data" in msg else msg
        if isinstance(data, str):
            import json
            try:
                data = json.loads(data)
            except ValueError:
                return
        if not isinstance(data, dict):
            return
        cb = self.__callbacks.get(data.get("name"))
        if cb is not None:
            cb(data.get("name"), data.get("content"))


ConfigClient = make_blocking(AsyncConfigClient, doc="Robot key/value configuration store (``config``).")
