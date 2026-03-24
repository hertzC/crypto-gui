# GUI Performance Findings & Requirements

## Background

When connecting the GUI to a local sim (`127.0.0.1:25006`), the GUI gradually consumed 100%+ CPU and eventually hung. The local sim sends data over loopback at maximum speed with zero network latency, unlike production where network latency naturally rate-limits the data. This served as a stress test that exposed several critical issues.

## Root Causes

### 1. No Message Throttling (Critical)

**Problem:** Every incoming UDP packet triggered full struct deserialization (`unpack()`) + Python data processing + Qt widget re-rendering on the main UI thread. With hundreds of messages per second from the local sim, the event queue filled faster than the GUI could drain it.

**Symptoms:** CPU at 100%+, GUI becomes unresponsive, eventual hang.

**Fix:** Added `_should_process()` in `gui.py` that throttles per message type (1s interval). For instrument info, throttling is per-expiry so all expiries still get updated. The throttle skips the expensive `unpack()` and downstream processing entirely.

```python
def _should_process(self, msg_type, interval=1.0):
    now = time.time()
    last = self._msg_throttle.get(msg_type, 0)
    if now - last < interval:
        return False
    self._msg_throttle[msg_type] = now
    return True
```

**Lesson:** Throttling must happen *before* expensive operations (struct deserialization), not just at the rendering layer.

### 2. Unbounded Table Row Growth (Critical)

**Problem:** `LogWindow.append_log()` and `TradeWindow.add_trade()` inserted rows indefinitely. Qt's `QTableWidget` performance degrades severely with thousands of rows — rendering, scrolling, and memory all suffer.

**Symptoms:** Gradual slowdown over time. Memory growth proportional to uptime.

**Fix:** Capped both at `MAX_ROWS = 500`. Oldest rows removed when limit exceeded.

```python
while self.table_widget.rowCount() > MAX_LOG_ROWS:
    self.table_widget.removeRow(0)
```

### 3. Instrument Info Per-Expiry Throttle Issue (Medium)

**Problem:** Instrument info messages arrive per-expiry. A global throttle (single key for all expiries) would only let 1 of N expiries through per cycle, leaving the option window empty for most expiries.

**Fix:** Throttle key includes the expiry date: `(msg_type, expiry_date)`, so each expiry independently gets 1 update/sec.

### 4. Vol Params Per-Expiry Render Throttle Issue (Medium)

**Problem:** `update_params()` is called in a loop for each expiry. A throttle inside `update_params()` would pass for the first expiry, set `_last_render_time`, then block all remaining expiries in the same loop iteration.

**Fix:** Removed window-level throttle from `update_params()`. The gui.py-level throttle on `VOL_FITTING_UPDATE` already ensures the entire batch (all expiries) arrives at most once per second.

**Lesson:** When a method is called in a loop, don't put a time-based throttle inside it. Throttle the caller instead.

## Performance Requirements Going Forward

### P1: Every window update path MUST be throttled

- All `on_tcp_data_received` branches must use `_should_process()` or equivalent
- New message types added in the future must include throttling
- The throttle should be *before* the `unpack()` call, not after

### P2: All append-only tables MUST have a row cap

- Any table that uses `insertRow()` without a corresponding `removeRow()` must define a `MAX_ROWS` constant
- This applies to: LogWindow, TradeWindow, and any future append-only tables

### P3: Per-expiry data must use per-expiry throttle keys

- Message types that arrive per-expiry (instrument info, vol fitting) must not use a single global throttle key
- Use `(msg_type, expiry)` tuples as throttle keys

### P4: Stress test with local sim before merging

- Run the GUI connected to the local sim for at least 5 minutes
- Monitor CPU usage — should stay under 60% on a single core
- Monitor memory — RSS should be stable (not growing)
- Verify all windows show data and update at ~1Hz

## Stress Test Checklist

| Check | Pass Criteria |
|-------|---------------|
| CPU after 1 min | < 60% on pinned core |
| CPU after 5 min | < 60% on pinned core (no creep) |
| Memory after 1 min | Baseline RSS noted |
| Memory after 5 min | RSS within 10% of baseline |
| Option window | Shows data for all selected expiries |
| Fitted/Fair vol params | Shows values for all expiries |
| Risk window | All expiry rows populated |
| Base price window | Table and plot updating |
| Log window | Rows capped, oldest removed |
| Trade windows | Rows capped, oldest removed |
| GUI responsiveness | Windows draggable, buttons clickable, no freeze |
