"""Service client base with API registration, as in ``unitree_sdk2py.rpc.client``.

Every service client is written once, as an ``Async*Client`` whose request
methods are coroutines. :func:`make_blocking` derives the blocking twin with
the same method names, arguments and return values as unitree_sdk2py, so DDS
code ports by changing imports and the ``ChannelFactoryInitialize`` line.
"""

import functools
import inspect
import json
import logging
from typing import Any, Optional, Tuple

from ..core import runtime
from ..core.connection import RobotConnection
from .client_base import ClientBase
from .internal import (
    RPC_API_ID_INTERNAL_API_VERSION,
    RPC_ERR_CLIENT_API_NOT_REG,
    RPC_INTERNAL_API_ID_MAX,
)

logger = logging.getLogger(__name__)


class Client(ClientBase):
    """Async service client. Subclasses register their api ids in ``Init()``.

    Args:
        serviceName: RPC service name (``rt/api/<serviceName>/request``).
        connection: Robot to talk to; default is the one given to
            ``ChannelFactoryInitialize``.
    """

    def __init__(self, serviceName: str, connection: Optional[RobotConnection] = None):
        super().__init__(serviceName, connection)
        self.__apiMapping = {}
        self.__apiVersion = None
        self.__apiTimeouts = {}

    def GetApiVersion(self):
        return self.__apiVersion

    async def GetServerApiVersion(self) -> Tuple[int, Optional[str]]:
        code, apiVersion = await self._CallBase(RPC_API_ID_INTERNAL_API_VERSION, "{}", 0)
        if code != 0:
            logger.debug("[Client] get server api version error: %s", code)
            return code, None
        return code, apiVersion

    def _SetApiVerson(self, apiVersion: str):
        self.__apiVersion = apiVersion

    def _RegistApi(self, apiId: int, proirity: int = 0):
        self.__apiMapping[apiId] = proirity

    def _SetApiMinTimeout(self, apiId: int, seconds: float):
        """The robot answers ``apiId`` only after ``seconds`` (blocking actions):
        its effective timeout is ``max(SetTimeout value, seconds)``."""
        self.__apiTimeouts[apiId] = float(seconds)

    def _TimeoutFor(self, apiId: int) -> float:
        return max(self.GetTimeout(), self.__apiTimeouts.get(apiId, 0.0))

    def IsApiRegistered(self, apiId: int) -> bool:
        return apiId <= RPC_INTERNAL_API_ID_MAX or apiId in self.__apiMapping

    def __CheckApi(self, apiId: int):
        if apiId > RPC_INTERNAL_API_ID_MAX:
            proirity = self.__apiMapping.get(apiId)
            if proirity is None:
                return RPC_ERR_CLIENT_API_NOT_REG, 0
            return 0, proirity
        return 0, 0

    async def _Call(self, apiId: int, parameter: str):
        ret, proirity = self.__CheckApi(apiId)
        if ret != 0:
            return ret, None
        return await self._CallBase(apiId, parameter, proirity)

    def _CallNoReply(self, apiId: int, parameter: str):
        ret, proirity = self.__CheckApi(apiId)
        if ret != 0:
            return ret
        return self._CallNoReplyBase(apiId, parameter, proirity)

    async def _CallRequestWithParamAndBin(self, apiId: int, requestParamter: str, requestBinary: list):
        ret, proirity = self.__CheckApi(apiId)
        if ret != 0:
            return ret, None
        return await self._CallRequestWithParamAndBinBase(apiId, requestParamter, requestBinary, proirity)

    def _CallRequestWithParamAndBinNoReply(self, apiId: int, requestParamter: str, requestBinary: list):
        ret, proirity = self.__CheckApi(apiId)
        if ret != 0:
            return ret
        return self._CallRequestWithParamAndBinNoReplyBase(apiId, requestParamter, requestBinary, proirity)

    async def _CallBinary(self, apiId: int, parameter: list):
        ret, proirity = self.__CheckApi(apiId)
        if ret != 0:
            return ret, None
        return await self._CallBinaryBase(apiId, parameter, proirity)

    def _CallBinaryNoReply(self, apiId: int, parameter: list):
        ret, proirity = self.__CheckApi(apiId)
        if ret != 0:
            return ret
        return self._CallBinaryNoReplyBase(apiId, parameter, proirity)

    # -- helpers for subclasses ---------------------------------------------

    async def _CallJson(self, apiId: int, parameter: Any = None) -> Tuple[int, Any]:
        """``_Call`` with a dict/list parameter, returning the decoded JSON reply."""
        code, data = await self._Call(apiId, json.dumps({} if parameter is None else parameter))
        return code, _loads(data) if code == 0 else None

    async def _CallCode(self, apiId: int, parameter: Any = None) -> int:
        code, _ = await self._Call(apiId, json.dumps({} if parameter is None else parameter))
        return code

    async def _CallField(self, apiId: int, field: str, parameter: Any = None) -> Tuple[int, Any]:
        """Call and return ``reply[field]`` (``None`` on error or when absent)."""
        code, data = await self._CallJson(apiId, parameter)
        if code != 0 or not isinstance(data, dict):
            return code, None
        return code, data.get(field)

    async def CallApi(self, apiId: int, parameter: Any = None, noReply: bool = False) -> Tuple[int, Any]:
        """Escape hatch: call any api id of this service, registered or not.

        ``parameter`` may be a dict/list (JSON-encoded) or a ready string.
        Returns ``(code, decoded_reply)``; ``(code, None)`` for ``noReply``.
        """
        param = parameter if isinstance(parameter, str) else json.dumps({} if parameter is None else parameter)
        if noReply:
            return self._CallNoReplyBase(apiId, param, 0), None
        code, data = await self._CallBase(apiId, param, 0)
        return code, _loads(data)


def _loads(data: Any) -> Any:
    if not isinstance(data, str):
        return data
    if data == "":
        return None
    try:
        return json.loads(data)
    except ValueError:
        return data


def make_blocking(async_cls: type, name: Optional[str] = None, doc: Optional[str] = None) -> type:
    """Derive a blocking client class from an async one.

    Every public coroutine method becomes a blocking method that runs the
    coroutine on the connection's loop and returns its result. Non-coroutine
    methods (``Init``, no-reply calls like ``Move``) are inherited unchanged.
    """
    namespace = {"__doc__": doc or async_cls.__doc__, "__module__": async_cls.__module__}
    for attr_name in dir(async_cls):
        if attr_name.startswith("_"):
            continue
        fn = inspect.getattr_static(async_cls, attr_name, None)
        if isinstance(fn, (staticmethod, classmethod)):
            continue
        if inspect.iscoroutinefunction(fn):
            namespace[attr_name] = _blocking_method(fn)
    cls_name = name or (async_cls.__name__[5:] if async_cls.__name__.startswith("Async") else async_cls.__name__ + "Sync")
    return type(cls_name, (async_cls,), namespace)


def _blocking_method(coro_fn):
    @functools.wraps(coro_fn)
    def method(self, *args, **kwargs):
        return runtime.call_blocking(self.connection.loop, coro_fn(self, *args, **kwargs))

    method.__signature__ = inspect.signature(coro_fn)
    return method
