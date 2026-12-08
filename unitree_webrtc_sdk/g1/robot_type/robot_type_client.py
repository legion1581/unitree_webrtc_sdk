"""G1 body variant (``robot_type_service``): same API as on R1.

``GetRobotType`` returns the variant id that selects the motor configuration; on a G1 it
names the joint set (for example ``"18"``); ``mode_machine`` in ``rt/lf/lowstate`` gives
the arm build (4 = 23-DoF, 5 = 29-DoF, 6 = 27-DoF).
"""
from ...r1.robot_type.robot_type_client import *  # noqa: F401,F403
