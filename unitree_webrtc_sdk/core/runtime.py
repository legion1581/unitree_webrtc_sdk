"""Event-loop plumbing shared by every connection.

aiortc objects (peer connection, data channel, timers) are bound to the
event loop they were created on. A :class:`RobotConnection` therefore owns
exactly one loop and every transport call is executed on it:

* blocking (DDS-style) users get a shared background loop thread, started
  lazily by :func:`background_loop`;
* asyncio users can connect from their own running loop, in which case the
  connection simply lives on that loop.

:func:`run_on` and :func:`call_blocking` hop coroutines onto the owning loop
from any thread or loop.
"""

import asyncio
import concurrent.futures
import threading
from typing import Any, Awaitable, Optional

_lock = threading.Lock()
_loop: Optional[asyncio.AbstractEventLoop] = None
_thread: Optional[threading.Thread] = None


def background_loop() -> asyncio.AbstractEventLoop:
    """Return the shared background event loop, starting its thread on first use."""
    global _loop, _thread
    with _lock:
        if _loop is None or _loop.is_closed():
            loop = asyncio.new_event_loop()
            ready = threading.Event()

            def _run():
                asyncio.set_event_loop(loop)
                loop.call_soon(ready.set)
                loop.run_forever()

            _thread = threading.Thread(target=_run, name="unitree-webrtc-loop", daemon=True)
            _thread.start()
            ready.wait()
            _loop = loop
        return _loop


def current_loop() -> Optional[asyncio.AbstractEventLoop]:
    """The loop running in this thread, or None."""
    try:
        return asyncio.get_running_loop()
    except RuntimeError:
        return None


async def run_on(loop: asyncio.AbstractEventLoop, coro: Awaitable) -> Any:
    """Await ``coro`` on ``loop``, from whatever loop the caller runs on."""
    if current_loop() is loop:
        return await coro
    fut = asyncio.run_coroutine_threadsafe(coro, loop)
    return await asyncio.wrap_future(fut)


def call_blocking(loop: asyncio.AbstractEventLoop, coro: Awaitable, timeout: Optional[float] = None) -> Any:
    """Run ``coro`` on ``loop`` and block the calling thread for the result.

    Raises RuntimeError when called from the loop's own thread, where blocking
    would deadlock (e.g. a blocking client call inside a subscriber callback;
    use the Async* client or schedule the call instead).
    """
    if current_loop() is loop:
        if asyncio.iscoroutine(coro):
            coro.close()
        raise RuntimeError(
            "blocking call made on the connection's own event loop; "
            "use the Async client (await ...) inside callbacks and coroutines on this loop"
        )
    fut = asyncio.run_coroutine_threadsafe(coro, loop)
    try:
        return fut.result(timeout)
    except concurrent.futures.TimeoutError:
        fut.cancel()
        raise


def call_soon(loop: asyncio.AbstractEventLoop, fn, *args) -> None:
    """Schedule a plain callable on ``loop`` (thread-safe, fire and forget)."""
    if current_loop() is loop:
        fn(*args)
    else:
        loop.call_soon_threadsafe(fn, *args)
