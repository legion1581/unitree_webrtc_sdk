"""
" service name
"""
AUDIO_SERVICE_NAME = "voice"

"""
" service api version
"""
AUDIO_API_VERSION = "1.0.0.0"

"""
" api id
"""
ROBOT_API_ID_AUDIO_TTS = 1001
ROBOT_API_ID_AUDIO_STOP_PLAY = 1004
ROBOT_API_ID_AUDIO_GET_VOLUME = 1005
ROBOT_API_ID_AUDIO_SET_VOLUME = 1006
ROBOT_API_ID_AUDIO_SET_RGB_LED = 1010
# extensions
ROBOT_API_ID_AUDIO_GET_VUI_MODE = 1007
ROBOT_API_ID_AUDIO_SET_VUI_MODE = 1008
ROBOT_API_ID_AUDIO_PLAY_WAV_FILE = 1009
ROBOT_API_ID_AUDIO_GET_WAKEUP_NAME = 1011
ROBOT_API_ID_AUDIO_SET_WAKEUP_NAME = 1012
ROBOT_API_ID_AUDIO_GET_ASR_ENABLE = 1013
ROBOT_API_ID_AUDIO_SET_ASR_ENABLE = 1014
ROBOT_API_ID_AUDIO_GET_OFFLINE_VOICE_ENABLE = 1015
ROBOT_API_ID_AUDIO_SET_OFFLINE_VOICE_ENABLE = 1016

"""
" TtsMaker speaker_id
"""
TTS_SPEAKER_CHINESE = 0
TTS_SPEAKER_ENGLISH = 1

"""
" voice assistant mode (GetVuiMode / SetVuiMode)
"""
VUI_MODE_WAKE_WORD = 1
VUI_MODE_PUSH_TO_TALK = 2     # L2 + Select on the remote
VUI_MODE_OFF = 3

"""
" playback state topic: {"play_state": 1} when sound starts, {"play_state": 0} when it ends
"""
AUDIO_PLAY_STATE_TOPIC = "rt/audio_msg/filter"

"""
" error code
"""
AUDIO_ERR_FAILED = 100        # bad JSON, missing / out-of-range value, or the action failed
