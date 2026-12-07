"""RPC constants, identical to ``unitree_sdk2py.rpc.internal``."""

# internal api id max
RPC_INTERNAL_API_ID_MAX = 100

# internal api id
RPC_API_ID_INTERNAL_API_VERSION = 1

# lease api id
RPC_API_ID_LEASE_APPLY = 101
RPC_API_ID_LEASE_RENEWAL = 102

# lease term default
RPC_LEASE_TERM = 1.0

# internal error
RPC_OK = 0
# client error
RPC_ERR_UNKNOWN = 3001
RPC_ERR_CLIENT_SEND = 3102
RPC_ERR_CLIENT_API_NOT_REG = 3103
RPC_ERR_CLIENT_API_TIMEOUT = 3104
RPC_ERR_CLIENT_API_NOT_MATCH = 3105
RPC_ERR_CLIENT_API_DATA = 3106
RPC_ERR_CLIENT_LEASE_INVALID = 3107
# server error
RPC_ERR_SERVER_SEND = 3201
RPC_ERR_SERVER_INTERNAL = 3202
RPC_ERR_SERVER_API_NOT_IMPL = 3203
RPC_ERR_SERVER_API_PARAMETER = 3204
RPC_ERR_SERVER_LEASE_DENIED = 3205
RPC_ERR_SERVER_LEASE_NOT_EXIST = 3206
RPC_ERR_SERVER_LEASE_EXIST = 3207

# Human-readable descriptions (support.unitree.com, "DDS_services").
RPC_ERROR_DESCRIPTIONS = {
    RPC_OK: "OK",
    RPC_ERR_UNKNOWN: "Unknown error",
    RPC_ERR_CLIENT_SEND: "Request sending error (client)",
    RPC_ERR_CLIENT_API_NOT_REG: "API not registered (client)",
    RPC_ERR_CLIENT_API_TIMEOUT: "Request timeout (client)",
    RPC_ERR_CLIENT_API_NOT_MATCH: "Request and response do not match (client)",
    RPC_ERR_CLIENT_API_DATA: "Invalid response data (client)",
    RPC_ERR_CLIENT_LEASE_INVALID: "Invalid lease (client)",
    RPC_ERR_SERVER_SEND: "Response sending error (server)",
    RPC_ERR_SERVER_INTERNAL: "Internal server error (server)",
    RPC_ERR_SERVER_API_NOT_IMPL: "API not implemented on the server (server)",
    RPC_ERR_SERVER_API_PARAMETER: "API parameter error (server)",
    RPC_ERR_SERVER_LEASE_DENIED: "Request rejected (server)",
    RPC_ERR_SERVER_LEASE_NOT_EXIST: "Invalid lease (server)",
    RPC_ERR_SERVER_LEASE_EXIST: "Lease already exists (server)",
}

_SERVICE_ERROR_DESCRIPTIONS = {}


def register_error_descriptions(descriptions: dict) -> None:
    """Let service modules add their own codes (sport 4xxx, robot_state 52xx...)."""
    _SERVICE_ERROR_DESCRIPTIONS.update(descriptions)


def rpc_error_description(code: int) -> str:
    """Human-readable text for an RPC / service error code."""
    if code in RPC_ERROR_DESCRIPTIONS:
        return RPC_ERROR_DESCRIPTIONS[code]
    return _SERVICE_ERROR_DESCRIPTIONS.get(code, f"Unknown error code ({code})")
