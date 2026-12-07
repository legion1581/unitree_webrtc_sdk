"""RPC request/response over the WebRTC data channel.

Same wire format as the DDS request/response (``unitree_api::msg::dds_::Request_``),
serialised as JSON by the robot's ``webrtc_bridge``::

    -> {"type": "req", "topic": "rt/api/<service>/request",
        "data": {"header": {"identity": {"id", "api_id"}, "policy": {"priority", "noreply"}},
                 "parameter": "<json string>", "binary": [...]}}
    <- {"type": "res", "topic": "rt/api/<service>/response",
        "data": {"header": {"identity": {"id", "api_id"}, "status": {"code"}},
                 "data": "<json string>" | bytes}}
"""

import asyncio
import logging
from typing import Any, List, Optional, Tuple

from ..core.channel import resolve_connection
from ..core.connection import ConnectionError as _ConnError
from ..core.connection import RobotConnection
from .internal import (
    RPC_ERR_CLIENT_API_DATA,
    RPC_ERR_CLIENT_API_NOT_MATCH,
    RPC_ERR_CLIENT_API_TIMEOUT,
    RPC_ERR_CLIENT_SEND,
)

logger = logging.getLogger(__name__)


class ClientBase:
    """Async transport half of a service client (counterpart of the DDS ``ClientBase``)."""

    def __init__(self, serviceName: str, connection: Optional[RobotConnection] = None):
        self.__serviceName = serviceName
        self.__connection = connection
        self.__timeout: Optional[float] = None
        self.__topic = "rt/api/" + serviceName + "/request"

    # -- configuration -------------------------------------------------------

    @property
    def connection(self) -> RobotConnection:
        """The robot this client talks to (resolved lazily from the default)."""
        if self.__connection is None:
            self.__connection = resolve_connection(None)
        return self.__connection

    @property
    def service_name(self) -> str:
        return self.__serviceName

    def SetTimeout(self, timeout: float):
        """RPC timeout in seconds (default: the connection's ``request_timeout``)."""
        self.__timeout = float(timeout)

    def GetTimeout(self) -> float:
        return self.__timeout if self.__timeout is not None else self.connection.request_timeout

    def _TimeoutFor(self, apiId: int) -> float:
        """Timeout for one api; subclasses extend it for calls the robot answers late."""
        return self.GetTimeout()

    # -- request building ----------------------------------------------------

    def __request(self, apiId: int, parameter: str, binary: Optional[list], priority: int,
                  noReply: bool, leaseId: int = 0) -> dict:
        header = {
            "identity": {"id": self.connection.next_request_id(), "api_id": int(apiId)},
            "policy": {"priority": int(priority or 0), "noreply": bool(noReply)},
        }
        if leaseId:
            header["lease"] = {"id": int(leaseId)}
        return {"header": header, "parameter": parameter or "", "binary": list(binary or [])}

    async def __send(self, request: dict) -> Tuple[int, Optional[dict]]:
        api_id = request["header"]["identity"]["api_id"]
        try:
            message = await self.connection.request(self.__topic, request, self._TimeoutFor(api_id))
        except asyncio.TimeoutError:
            logger.debug("%s api %s: timeout", self.__serviceName, api_id)
            return RPC_ERR_CLIENT_API_TIMEOUT, None
        except _ConnError as e:
            logger.debug("%s api %s: %s", self.__serviceName, api_id, e)
            return RPC_ERR_CLIENT_SEND, None
        except Exception as e:  # transport raised (channel closed mid-flight, ...)
            logger.debug("%s api %s: send failed: %r", self.__serviceName, api_id, e)
            return RPC_ERR_CLIENT_SEND, None

        response = message.get("data") if isinstance(message, dict) else None
        try:
            header = response["header"]
            code = int(header["status"]["code"])
            got = header["identity"]["api_id"]
        except (TypeError, KeyError, ValueError):
            return RPC_ERR_CLIENT_API_DATA, None
        if got != api_id:
            return RPC_ERR_CLIENT_API_NOT_MATCH, None
        return code, response

    # -- calls -----------------------------------------------------------------

    async def _CallBase(self, apiId: int, parameter: str, priority: int = 0, leaseId: int = 0) -> Tuple[int, Any]:
        code, response = await self.__send(self.__request(apiId, parameter, None, priority, False, leaseId))
        if response is None:
            return code, None
        data = response.get("data")
        if isinstance(data, (bytes, bytearray)):
            data = bytes(data).decode("utf-8", "replace")
        return code, data

    def _CallNoReplyBase(self, apiId: int, parameter: str, priority: int = 0, leaseId: int = 0) -> int:
        try:
            self.connection.publish_request_noreply(
                self.__topic, self.__request(apiId, parameter, None, priority, True, leaseId))
        except Exception as e:
            logger.debug("%s api %s: no-reply send failed: %r", self.__serviceName, apiId, e)
            return RPC_ERR_CLIENT_SEND
        return 0

    async def _CallBinaryBase(self, apiId: int, parameter: List[int], priority: int = 0,
                              leaseId: int = 0) -> Tuple[int, Optional[bytes]]:
        code, response = await self.__send(self.__request(apiId, "", parameter, priority, False, leaseId))
        return code, _binary_of(response)

    def _CallBinaryNoReplyBase(self, apiId: int, parameter: List[int], priority: int = 0, leaseId: int = 0) -> int:
        try:
            self.connection.publish_request_noreply(
                self.__topic, self.__request(apiId, "", parameter, priority, True, leaseId))
        except Exception:
            return RPC_ERR_CLIENT_SEND
        return 0

    async def _CallRequestWithParamAndBinBase(self, apiId: int, requestParamter: str, requestBinary: List[int],
                                              priority: int = 0, leaseId: int = 0) -> Tuple[int, Any]:
        code, response = await self.__send(
            self.__request(apiId, requestParamter, requestBinary, priority, False, leaseId))
        if response is None:
            return code, None
        data = response.get("data")
        if isinstance(data, (bytes, bytearray)):
            return code, bytes(data)
        return code, data

    def _CallRequestWithParamAndBinNoReplyBase(self, apiId: int, requestParamter: str, requestBinary: List[int],
                                               priority: int = 0, leaseId: int = 0) -> int:
        try:
            self.connection.publish_request_noreply(
                self.__topic, self.__request(apiId, requestParamter, requestBinary, priority, True, leaseId))
        except Exception:
            return RPC_ERR_CLIENT_SEND
        return 0


def _binary_of(response: Optional[dict]) -> Optional[bytes]:
    if response is None:
        return None
    data = response.get("data")
    if isinstance(data, (bytes, bytearray)):
        return bytes(data)
    binary = response.get("binary")
    if isinstance(binary, (bytes, bytearray)):
        return bytes(binary)
    if isinstance(binary, list) and binary:
        return bytes(binary)
    return None
