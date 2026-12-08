"""
" service name
"""
LOCO_SERVICE_NAME = "sport"

"""
" service api version
"""
LOCO_API_VERSION = "1.0.0.0"

"""
" api id
"""
ROBOT_API_ID_LOCO_GET_FSM_ID = 7001
ROBOT_API_ID_LOCO_GET_FSM_MODE = 7002
ROBOT_API_ID_LOCO_GET_BALANCE_MODE = 7003
ROBOT_API_ID_LOCO_GET_SWING_HEIGHT = 7004
ROBOT_API_ID_LOCO_GET_STAND_HEIGHT = 7005
ROBOT_API_ID_LOCO_GET_PHASE = 7006
ROBOT_API_ID_LOCO_GET_ARM_SDK_STATUS = 7007

ROBOT_API_ID_LOCO_FSM_API = 7100
ROBOT_API_ID_LOCO_SET_FSM_ID = 7101
ROBOT_API_ID_LOCO_SET_BALANCE_MODE = 7102
ROBOT_API_ID_LOCO_SET_SWING_HEIGHT = 7103
ROBOT_API_ID_LOCO_SET_STAND_HEIGHT = 7104
ROBOT_API_ID_LOCO_SET_VELOCITY = 7105
ROBOT_API_ID_LOCO_SET_ARM_TASK = 7106
ROBOT_API_ID_LOCO_SET_SPEED_MODE = 7107
ROBOT_API_ID_LOCO_SET_PUNCH_API = 7108
ROBOT_API_ID_LOCO_SET_ARM_SDK_STATUS = 7109

ROBOT_API_ID_LOCO_MOTION_STOP = 7202

"""
" FSM ids (SetFsmId / rt/sportmodestate.fsm_id)
"""
H2_FSM_INVALID = 0            # boot state
H2_FSM_PASSIVE = 1            # damping
H2_FSM_PROTECTION = 2         # fixed pose, robot on its support
H2_FSM_SIT = 3                # fixed pose, robot on its support
H2_FSM_FIX_STAND = 4          # fixed standing pose without balance, robot on its support
H2_FSM_BEYOND_MIMIC = 100
H2_FSM_HUMAN_MIMIC = 502
H2_FSM_HUMAN_MIMIC_2 = 503
H2_FSM_TRAJ_LOCO = 504
H2_FSM_HUMAN_TELEOP = 515
H2_FSM_MIMIC = 550            # mimic dances: SetFsmId(550000 + motion id)
H2_FSM_HYBRID_WALK = 601      # walking, SetVelocity
H2_FSM_WALK_NEW = 701         # walking, remote sticks only
H2_FSM_PHASE_WALK = 703       # walking, SetVelocity and arm gestures
H2_FSM_GET_UP = 802
H2_FSM_LIE_DOWN = 803
H2_FSM_INBOX = 1100
H2_FSM_READY_BOX = 1101

H2_FSM_NAMES = {
    0: "Invalid",
    1: "Passive",
    2: "Protection",
    3: "Sit",
    4: "FixStand",
    100: "BeyondMimic",
    502: "HumanMimic",
    503: "HumanMimic2",
    504: "TrajLoco",
    515: "HumanTeleop",
    550: "HumanMimicGlobal",
    601: "HybridWalk",
    701: "WalkNew",
    703: "PhaseWalk",
    802: "Getup",
    803: "Liedown",
    1100: "Inbox",
    1101: "ReadyBox",
}

# Walking states: the robot balances and walks; SetFsmId switches between them.
H2_WALK_FSM_IDS = frozenset({601, 701, 703})
# States that follow SetVelocity / Move (701 follows the remote sticks only).
H2_VELOCITY_FSM_IDS = frozenset({601, 703})

# Mimic dances: SetFsmId(H2_MIMIC_BASE + motion_id); the list comes from GetMimicMotions().
H2_MIMIC_BASE = 550000

"""
" FSM API (7100) of the mimic state (fsm_id 550)
"""
H2_MIMIC_API_LIST = 1

"""
" arm release (arm service ExecuteAction(99)): lowers the handshake pose of SetTaskId(2)
"""
H2_ARM_RELEASE = 99

"""
" error code
"""
LOCO_ERR_STATE_NOT_AVAILABLE = 7301   # getter not served in the current state
LOCO_ERR_INVALID_TASK_ID = 7303       # SetTaskId > 3
LOCO_ERR_FSM_API = -1                 # FsmApi for a state without that API

"""
" SetVelocity duration that keeps the command active until changed (as Move(..., continous_move=True))
"""
LOCO_CONTINUOUS_DURATION = 864000.0
