"""Rolling-window performance metrics for parse/render timing."""

import time


class PerfTracker:
    """Tracks parse/render latency and FPS over a rolling time window."""

    def __init__(self, window_secs: float = 2.0):
        self._window = window_secs
        self._parse_times: list[tuple[float, float]] = []
        self._render_times: list[tuple[float, float]] = []
        self._inst_counts: list[tuple[float, int]] = []

    def record(self, parse_ms: float, render_ms: float, inst_count: int) -> None:
        now = time.time()
        self._parse_times.append((now, parse_ms))
        self._render_times.append((now, render_ms))
        self._inst_counts.append((now, inst_count))
        self._prune(now)

    def _prune(self, now: float) -> None:
        cutoff = now - self._window
        self._parse_times = [(t, v) for t, v in self._parse_times if t >= cutoff]
        self._render_times = [(t, v) for t, v in self._render_times if t >= cutoff]
        self._inst_counts = [(t, v) for t, v in self._inst_counts if t >= cutoff]

    def summary(self) -> str:
        if not self._render_times:
            return ""
        fps = len(self._render_times) / self._window
        avg_render = sum(v for _, v in self._render_times) / len(self._render_times)
        avg_parse = sum(v for _, v in self._parse_times) / len(self._parse_times) if self._parse_times else 0
        counts = [v for _, v in self._inst_counts]
        return f"Parse:{avg_parse:.1f}ms Render:{avg_render:.1f}ms N:{min(counts)}-{max(counts)} FPS:{fps:.0f}"
