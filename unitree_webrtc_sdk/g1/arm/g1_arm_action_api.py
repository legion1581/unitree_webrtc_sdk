"""
" service name
"""
ARM_ACTION_SERVICE_NAME = "arm"

"""
" service api version
"""
ARM_ACTION_API_VERSION = "1.0.0.14"

"""
" api id
"""
ROBOT_API_ID_ARM_ACTION_EXECUTE_ACTION = 7106
ROBOT_API_ID_ARM_ACTION_GET_ACTION_LIST = 7107
ROBOT_API_ID_ARM_ACTION_EXECUTE_CUSTOM_ACTION = 7108
ROBOT_API_ID_ARM_ACTION_RENAME_CUSTOM_ACTION = 7109
ROBOT_API_ID_ARM_ACTION_TEACH = 7110
ROBOT_API_ID_ARM_ACTION_PAUSE_TEACH = 7111
ROBOT_API_ID_ARM_ACTION_DELETE_TEACH_ACTION = 7112
ROBOT_API_ID_ARM_ACTION_STOP_CUSTOM_ACTION = 7113

"""
" preset action ids
"""
action_map = {
    "release arm": 99,
    "turn back wave": 1,       # only in the 500 / 501 walking states
    "two-hand kiss": 11,
    "left kiss": 12,
    "right kiss": 13,
    "hands up": 15,
    "clap": 17,
    "high five": 18,
    "hug": 19,
    "heart": 20,               # 29-DoF / 27-DoF
    "right heart": 21,         # 29-DoF / 27-DoF
    "reject": 22,
    "right hand up": 23,
    "x-ray": 24,
    "face wave": 25,
    "high wave": 26,
    "shake hand": 27,
    "box win left": 28,        # 29-DoF / 27-DoF
    "box win right": 29,       # 29-DoF / 27-DoF
    "box win both": 30,        # 29-DoF / 27-DoF
    "right arm forward": 31,   # 23-DoF only
    "right hand on mouth": 32, # 23-DoF only
    "hand on heart": 33,
    "hands up right": 34,
    "emphasize": 35,           # 23-DoF only
    "forward push": 36,        # 29-DoF / 27-DoF
}

ARM_ACTION_RELEASE = 99

"""
" FSM ids in which arm actions run
"""
ARM_ACTION_FSM_IDS = frozenset({500, 501, 502, 801, 802, 2001})

"""
" action state topic: {"holding": bool, "id": int, "name": str} at 10 Hz while an
" action, teach or release runs (id 100 = custom action playing, -1 = teaching,
" 99 = releasing); one idle frame (id 0) follows, then the topic is silent
"""
ARM_ACTION_STATE_TOPIC = "rt/arm/action/state"

"""
" error code
"""
ARM_ACTION_ERR_COMMON = 7399
ARM_ACTION_ERR_ARMSDK_OCCUPIED = 7400
ARM_ACTION_ERR_ARM_HOLDING = 7401
ARM_ACTION_ERR_INVALID_ACTION_ID = 7402
ARM_ACTION_ERR_LOAD_ACTION_FILE = 7403
ARM_ACTION_ERR_FSM_UNAVAILABLE = 7404
ARM_ACTION_ERR_ACTION_FILE_EXIST = 7405
ARM_ACTION_ERR_LOW_BATTERY = 7406
ARM_ACTION_ERR_MOTOR = 7407
