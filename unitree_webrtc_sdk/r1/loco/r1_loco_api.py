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
ROBOT_API_ID_LOCO_SET_FSM_ID = 7101
ROBOT_API_ID_LOCO_SET_VELOCITY = 7105

"""
" FSM ids (SetFsmId / rt/sportmodestate.fsm_id)
"""
R1_FSM_ZERO_TORQUE = 0
R1_FSM_DAMP = 1
R1_FSM_STANCE = 4             # locked stand
R1_FSM_KEEP = 5
R1_FSM_MOVE_TO = 6            # transition into Stance
R1_FSM_SIT_DOWN = 7
R1_FSM_LOCOMOTION = 811       # walk / run (Air: 830)
R1_FSM_AMP_MOTION = 812
R1_FSM_LOCOMOTION_STRAIGHT_KNEE = 813
R1_FSM_LOCOMOTION_WALK = 814
R1_FSM_AMP_MOTION_22DOF = 815
R1_FSM_ARM_SDK_LOCOMOTION = 816   # walk with the arms under arm-action control (Air: 831)
R1_FSM_AIR_LOCOMOTION = 830
R1_FSM_AIR_ARM_SDK_LOCOMOTION = 831
R1_FSM_LOCOMOTION_GAIT = 832
R1_FSM_ARM_SDK_LOCOMOTION_GAIT = 833
R1_FSM_LIE_TO_STAND = 701
R1_FSM_STAND_TO_LIE = 702
R1_FSM_DANCE_1 = 602
R1_FSM_DANCE_2 = 603          # Pro / EDU
R1_FSM_DANCE_3 = 604
R1_FSM_KUNG_FU = 607
R1_FSM_DANCE_5 = 608          # Pro / EDU

R1_FSM_NAMES = {
    0: "ZeroTorque",
    1: "Damp",
    4: "Stance",
    5: "Keep",
    6: "MoveTo",
    7: "SitDown",
    811: "Locomotion",
    812: "AmpMotion",
    813: "LocomotionStraightKnee",
    814: "LocomotionWalk",
    815: "AmpMotion22Dof",
    816: "ArmSdkLocomotion",
    830: "Locomotion",
    831: "ArmSdkLocomotion",
    832: "LocomotionGait",
    833: "ArmSdkLocomotionGait",
    701: "Lie2StandUp",
    702: "StandUp2Lie",
    602: "Dance1",
    603: "Dance2",
    604: "Dance3",
    607: "KungFu",
    608: "Dance5",
}

# Dances, entered from Stance (4).
R1_DANCES = (R1_FSM_DANCE_1, R1_FSM_DANCE_2, R1_FSM_DANCE_3, R1_FSM_KUNG_FU, R1_FSM_DANCE_5)

# Walking states: SetVelocity / Move act here only.
R1_LOCOMOTION_FSM_IDS = frozenset({811, 812, 813, 814, 815, 816, 830, 831, 832, 833})

"""
" error code
"""
LOCO_ERR_TRANSITION_NOT_ALLOWED = 1001   # target not reachable from the current state
LOCO_ERR_TRANSITION_BLOCKED = 1002       # target black-listed in the current state
LOCO_ERR_UNKNOWN_FSM_ID = 1003           # no such state on this robot
LOCO_ERR_STATE_NOT_AVAILABLE = 7301
LOCO_ERR_INVALID_FSM_ID = 7302
LOCO_ERR_INVALID_TASK_ID = 7303
LOCO_ERR_FSM_ID_HIDDEN = 7304            # GetFsmId in a state that does not report its id
LOCO_ERR_BAD_PARAMETER = 3202            # malformed request (missing key, wrong type)

# SetVelocity answers 127 when it accepts the command; the client reports that as 0.
LOCO_VELOCITY_ACCEPTED = 127

"""
" SetVelocity duration that keeps the command active until changed (as Move(..., continous_move=True))
"""
LOCO_CONTINUOUS_DURATION = 864000.0
