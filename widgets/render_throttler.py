import time


class RenderThrottler:
    """Utility to throttle render/update calls to a configurable interval."""

    def __init__(self, interval: float = 1.0):
        self._last_render_time = 0.0
        self._interval = interval

    def should_render(self) -> bool:
        now = time.time()
        if now - self._last_render_time < self._interval:
            return False
        self._last_render_time = now
        return True
