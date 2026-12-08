"""Current FSM state of an H2, from ``rt/sportmodestate``.

Each frame carries ``fsm_id`` (see :data:`~unitree_webrtc_sdk.h2.loco.h2_loco_api.H2_FSM_NAMES`),
``fsm_mode`` (0 free for a state change, 1 busy), ``task_id`` and ``task_time``.
``SetFsmId`` answers 0 before the switch and a change the robot does not allow is
dropped without an error, so this topic is the way to see whether a switch happened.
"""
from ...g1.loco.g1_loco_state import LOCO_STATE_TOPIC  # noqa: F401
from ...g1.loco.g1_loco_state import LocoStateMonitor as _G1LocoStateMonitor
from .h2_loco_api import H2_FSM_NAMES


def fsm_name(fsm_id: int) -> str:
    """Name of an FSM id (``"FSM<id>"`` when unknown)."""
    return H2_FSM_NAMES.get(int(fsm_id), f"FSM{int(fsm_id)}")


class LocoStateMonitor(_G1LocoStateMonitor):
    """Live FSM id of one H2.

    ::

        mon = LocoStateMonitor().Start(lambda fsm_id, name: print(fsm_id, name))
        loco.HybridWalk()
        mon.WaitFor(601, timeout=5)

    The callback runs on the connection's event loop thread whenever ``fsm_id`` changes.
    """

    _names = H2_FSM_NAMES
