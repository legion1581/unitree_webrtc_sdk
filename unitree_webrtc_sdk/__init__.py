"""WebRTC SDK for Unitree robots.

DDS-style service clients and channels over the robot's WebRTC bridge, using
``unitree_webrtc_connect`` as transport. Port DDS code by swapping the import prefix and replacing
``ChannelFactoryInitialize(0, "eth0")`` with a :class:`RobotConnection`.
"""

from .core.channel import ChannelFactoryInitialize, ChannelPublisher, ChannelSubscriber
from .core.connection import RobotConnection
from .core.logging import enable_logging
from .core.msg import Msg
from .core.robot_type import RobotType
from .rpc.internal import rpc_error_description

__version__ = "1.2.0"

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
