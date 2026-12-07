"""
" service name
"""
VUI_SERVICE_NAME = "vui"

"""
" service api version
"""
VUI_API_VERSION = "1.0.0.1"

"""
" api id
"""
VUI_API_ID_SETSWITCH = 1001
VUI_API_ID_GETSWITCH = 1002
VUI_API_ID_SETVOLUME = 1003
VUI_API_ID_GETVOLUME = 1004
VUI_API_ID_SETBRIGHTNESS = 1005
VUI_API_ID_GETBRIGHTNESS = 1006
# not in the official SDK (vui_service 1.0.6.9)
VUI_API_ID_SETLED = 1007
VUI_API_ID_QUITLED = 1008        # never answered by the robot -> sent no-reply
VUI_API_ID_GETGPSSWITCH = 1010
VUI_API_ID_SETGPSSWITCH = 1011

"""
" error code (vui_service answers every failure with 100)
"""
VUI_ERR_FAILED = 100

"""
" LED colors accepted by SetLed
"""
VUI_LED_COLORS = ("white", "red", "yellow", "blue", "green", "cyan", "purple")


class VUI_COLOR:
    WHITE = "white"
    RED = "red"
    YELLOW = "yellow"
    BLUE = "blue"
    GREEN = "green"
    CYAN = "cyan"
    PURPLE = "purple"
