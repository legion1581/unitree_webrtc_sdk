"""Small, idempotent adaptations of the ``unitree_webrtc_connect`` transport.

* status lines the transport prints to stdout go to the
  ``unitree_webrtc_connect`` logger instead;
* the owning connection's media callbacks are attached to the video/audio
  channels as soon as the transport creates them (inside ``connect()``,
  before any track can arrive);
* robot error reports (``errors`` / ``add_error`` / ``rm_error`` data-channel
  messages) are offered to the owning :class:`RobotConnection` first, so
  applications get them as callbacks instead of console prints.
"""

import logging

import unitree_webrtc_connect.webrtc_datachannel as _dc_mod
import unitree_webrtc_connect.webrtc_driver as _drv_mod
import unitree_webrtc_connect.unitree_auth as _auth_mod
import unitree_webrtc_connect.webrtc_audio as _audio_mod
import unitree_webrtc_connect.webrtc_video as _video_mod

_log = logging.getLogger("unitree_webrtc_connect")
_applied = False

ERROR_MSG_TYPES = ("errors", "add_error", "rm_error")


def _log_status(status_type, status_message):
    _log.info("%s: %s", status_type, status_message)


def apply() -> None:
    global _applied
    if _applied:
        return
    _applied = True

    for mod in (_dc_mod, _drv_mod, _auth_mod):
        if hasattr(mod, "print_status"):
            mod.print_status = _log_status

    cls = _dc_mod.WebRTCDataChannel
    original = cls.handle_response

    async def handle_response(self, msg):
        hook = getattr(self.conn, "_sdk_message_hook", None)
        if hook is not None and hook(msg):
            return
        await original(self, msg)

    cls.handle_response = handle_response

    def _hook_media(channel_cls, attr):
        init = channel_cls.__init__

        def __init__(self, pc, datachannel, *a, **kw):
            init(self, pc, datachannel, *a, **kw)
            cb = getattr(getattr(datachannel, "conn", None), attr, None)
            if cb is not None:
                self.add_track_callback(cb)

        channel_cls.__init__ = __init__

    _hook_media(_video_mod.WebRTCVideoChannel, "_sdk_video_track_callback")
    _hook_media(_audio_mod.WebRTCAudioChannel, "_sdk_audio_frame_callback")
