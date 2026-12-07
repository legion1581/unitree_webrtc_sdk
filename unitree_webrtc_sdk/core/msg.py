"""JSON message wrapper with attribute access.

Messages arrive over the data channel as JSON. Wrapping them in
:class:`Msg` lets code written against the DDS IDL types keep working:
``msg.imu_state.rpy[0]`` and ``msg["imu_state"]["rpy"][0]`` are equivalent.
"""

from typing import Any


class Msg(dict):
    """A dict whose keys are also attributes, recursively."""

    __slots__ = ()

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError:
            raise AttributeError(name) from None

    def __setattr__(self, name: str, value: Any) -> None:
        self[name] = value

    def __delattr__(self, name: str) -> None:
        try:
            del self[name]
        except KeyError:
            raise AttributeError(name) from None

    def __getitem__(self, key):
        return _wrap(dict.__getitem__(self, key))

    def get(self, key, default=None):
        return _wrap(dict.get(self, key, default))

    def __dir__(self):
        return list(self.keys()) + list(dict.__dir__(self))


class MsgList(list):
    """A list whose dict items are returned as :class:`Msg`."""

    __slots__ = ()

    def __getitem__(self, index):
        item = list.__getitem__(self, index)
        if isinstance(index, slice):
            return MsgList(item)
        return _wrap(item)

    def __iter__(self):
        for item in list.__iter__(self):
            yield _wrap(item)


def _wrap(value: Any) -> Any:
    if isinstance(value, dict) and not isinstance(value, Msg):
        return Msg(value)
    if isinstance(value, list) and not isinstance(value, MsgList):
        return MsgList(value)
    return value


def to_msg(value: Any) -> Any:
    """Wrap a decoded JSON value so nested dicts get attribute access."""
    return _wrap(value)
