"""WebRTC SDK for Unitree robots.

Mirrors ``unitree_sdk2py`` (module paths, client classes, method names and
return values) over the robot's WebRTC bridge, using ``unitree_webrtc_connect``
as transport. Port DDS code by swapping the import prefix and replacing
``ChannelFactoryInitialize(0, "eth0")`` with a :class:`RobotConnection`.
"""

from .core.channel import ChannelFactoryInitialize, ChannelPublisher, ChannelSubscriber
from .core.connection import RobotConnection
from .core.logging import enable_logging
from .core.msg import Msg
from .core.robot_type import RobotType
from .rpc.internal import rpc_error_description

__version__ = "1.0.0"

__all__ = [
    "RobotConnection",
    "RobotType",
    "ChannelFactoryInitialize",
    "ChannelSubscriber",
    "ChannelPublisher",
    "Msg",
    "rpc_error_description",
    "enable_logging",
    "__version__",
]
