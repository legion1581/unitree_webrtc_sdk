"""H2 upper-body gestures and taught actions (``arm``).

Same service as on G1: the presets of :data:`~unitree_webrtc_sdk.h2.arm.h2_arm_action_api.action_map`
run in PhaseWalk (703); in other states the robot answers 7404. A gesture that holds its final
pose keeps the arms until it is released with 99 (or the same id), or after 20 s.
"""
from ...g1.arm.g1_arm_action_client import (  # noqa: F401
    ArmActionStateMonitor,
    AsyncG1ArmActionClient as AsyncH2ArmActionClient,
    G1ArmActionClient as H2ArmActionClient,
)
from .h2_arm_action_api import *  # noqa: F401,F403
