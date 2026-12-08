"""H2 upper-body gestures (``arm``): same service and API ids as on G1."""
from ...g1.arm.g1_arm_action_api import *  # noqa: F401,F403
from ...g1.arm.g1_arm_action_api import action_map as _g1_action_map

"""
" preset action ids on H2 (all build-independent; "turn back wave" (1) needs a G1 walking state)
"""
action_map = {name: aid for name, aid in _g1_action_map.items() if aid != 1}
action_map.update({"nod": 37, "shake head": 38})

"""
" FSM ids in which arm actions run on H2: PhaseWalk
"""
H2_ARM_ACTION_FSM_IDS = frozenset({703})
