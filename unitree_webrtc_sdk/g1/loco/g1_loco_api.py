from enum import IntEnum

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
ROBOT_API_ID_LOCO_GET_PHASE = 7006  # deprecated
ROBOT_API_ID_LOCO_GET_ARM_SDK_STATUS = 7007

ROBOT_API_ID_LOCO_FSM_API = 7100
ROBOT_API_ID_LOCO_SET_FSM_ID = 7101
ROBOT_API_ID_LOCO_SET_BALANCE_MODE = 7102
ROBOT_API_ID_LOCO_SET_SWING_HEIGHT = 7103
ROBOT_API_ID_LOCO_SET_STAND_HEIGHT = 7104
ROBOT_API_ID_LOCO_SET_VELOCITY = 7105
ROBOT_API_ID_LOCO_SET_ARM_TASK = 7106
ROBOT_API_ID_LOCO_SET_SPEED_MODE = 7107
ROBOT_API_ID_LOCO_SET_ARM_SDK_STATUS = 7109
ROBOT_API_ID_LOCO_SWITCH_TO_USER_CTRL = 7110
ROBOT_API_ID_LOCO_SWITCH_TO_INTERNAL_CTRL = 7111
ROBOT_API_ID_LOCO_HAND_SDK = 7112


class InternalFsmMode(IntEnum):
    """SwitchToInternalCtrl target: previous state, Damp, or running (801)."""
    LAST = 0
    PASSIVE = 1
    WALKRUN = 2


"""
" FSM ids (SetFsmId / rt/sportmodestate.fsm_id)
"""
G1_FSM_ZERO_TORQUE = 0
G1_FSM_DAMP = 1
G1_FSM_SQUAT = 2              # position-controlled squat
G1_FSM_SIT = 3
G1_FSM_LOCK_STAND = 4         # locked stand, no balance
G1_FSM_HYBRID_RUN = 200
G1_FSM_TERRAIN_BLIND = 201
G1_FSM_PLANE_ENCODER = 202
G1_FSM_WAIST_CONTROL = 203
G1_FSM_SHOT = 210
G1_FSM_STAND = 300
G1_FSM_LOCOMOTION = 500       # walk (23-DoF and 27-DoF)
G1_FSM_LOCOMOTION_WBC = 501   # walk (29-DoF)
G1_FSM_HUMAN_MIMIC_2 = 503
G1_FSM_TRAJ_LOCO = 504
G1_FSM_PUNCH = 505
G1_FSM_MIMIC = 550            # mimic motions: SetFsmId(550000 + motion id)
G1_FSM_FACE_DOWN_GET_UP = 700
G1_FSM_LIE_TO_STAND = 702     # get up from lying face up
G1_FSM_SQUAT_TO_STAND = 703
G1_FSM_NORMAL_WALK = 704
G1_FSM_SQUAT_TOGGLE = 706     # squat <-> stand
G1_FSM_ANY_TO_SQUAT = 707
G1_FSM_RUN = 801
G1_FSM_WALK_RUN = 802
G1_FSM_STAIR_LOCO = 812
G1_FSM_USER_CTRL = 1000       # low-level control by the user (rt/lowcmd over DDS)
G1_FSM_ADAPTIVE_GET_UP = 1001

G1_FSM_NAMES = {
    0: "ZeroTorque",
    1: "Damp",
    2: "Squat",
    3: "Sit",
    4: "LockStand",
    200: "HybridRun",
    201: "TerrainBlind",
    202: "PlaneEncoder",
    203: "WaistControl",
    210: "Shot",
    300: "Stand",
    500: "Locomotion",
    501: "LocomotionWBC",
    502: "HumanMimic",
    503: "HumanMimic2",
    504: "TrajLoco",
    505: "Punch",
    550: "Mimic",
    700: "FaceDownGetUp",
    702: "Lie2StandUp",
    703: "Squat2Stand",
    704: "NormalWalk",
    705: "Jump",
    706: "SquatToggle",
    707: "Any2Squat",
    710: "TransitionTest",
    801: "Run",
    802: "WalkRun",
    812: "StairLoco",
    1000: "UserCtrl",
    1001: "AdaptiveGetUp",
}

# Walking / running states: SetVelocity / Move act here.
G1_LOCOMOTION_FSM_IDS = frozenset({200, 201, 202, 203, 500, 501, 503, 504, 505, 704, 801, 802, 812})

# Mimic motions: SetFsmId(G1_MIMIC_BASE + motion_id); the list comes from GetMimicMotions().
G1_MIMIC_BASE = 550000

# Machine type (rt/lowstate.mode_machine): 4 = 23-DoF, 5 = 29-DoF, 6 = 27-DoF.
G1_MODE_MACHINE_23DOF = 4
G1_MODE_MACHINE_29DOF = 5
G1_MODE_MACHINE_27DOF = 6

"""
" FSM API (7100) of the mimic state (fsm_id 550)
"""
G1_MIMIC_API_LIST = 1
G1_MIMIC_API_PAUSE = 2
G1_MIMIC_API_STOP = 6

"""
" error code
"""
LOCO_ERR_STATE_NOT_AVAILABLE = 7301   # getter not served in the current state
LOCO_ERR_INVALID_FSM_ID = 7302
LOCO_ERR_INVALID_TASK_ID = 7303       # SetTaskId > 3
LOCO_ERR_PARSE = 1005                 # SetFsmId(550) without a motion id

"""
" SetVelocity duration that keeps the command active until changed (as Move(..., continous_move=True))
"""
LOCO_CONTINUOUS_DURATION = 864000.0
