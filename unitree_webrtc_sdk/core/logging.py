import logging


def enable_logging(level=logging.INFO, transport_level=logging.WARNING) -> None:
    """Print SDK logs to stderr. The library never configures logging on its own.

    ``transport_level`` applies to ``unitree_webrtc_connect`` / aiortc / aioice,
    which are chatty at INFO.
    """
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s"))
    sdk = logging.getLogger("unitree_webrtc_sdk")
    sdk.setLevel(level)
    if not any(isinstance(h, logging.StreamHandler) for h in sdk.handlers):
        sdk.addHandler(handler)
    for name in ("unitree_webrtc_connect", "aiortc", "aioice", "root"):
        logging.getLogger(name).setLevel(transport_level)
