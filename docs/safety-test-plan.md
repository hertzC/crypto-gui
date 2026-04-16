# Safety Feature Test Plan

Branch: `safety/order-entry-guardrails`

Three layers of verification: **automated unit tests** (run on every commit via pre-commit hook),
**manual GUI tests** (requires running GUI, no server needed), and **sim integration tests**
(requires GUI + sim server with quotes live).

Legend: ✅ Done  ⬜ Pending

---

## 1. Automated Unit Tests (97 total, all passing)

| Suite | Tests | Coverage |
|---|---|---|
| `test_safety_phase0.py` | 28 | RiskLimits clamping/floors/ceilings, ConnectionStateBus, AuditLog, NotionalResult, RefPrice |
| `test_safety_phase1.py` | 45 | SessionRiskTracker, BUY/SELL direction widget, price-band check (directional), notional/qty computation |
| `test_safety_phase2.py` | 10 | TCP reconnect backoff, no double-scheduling, counter reset, safe send/teardown |

Run: `bash tools/run_tests.sh`

---

## 2. Manual GUI Tests (no server required)

### 2.1 Mock/Prod Banner
| # | Test | Expected | Status |
|---|---|---|---|
| M1 | Launch `python gui.py` (prod config) | Red "PROD" banner at top of control window, title says "GUI Control — PROD" | ✅ |
| M2 | Launch `python gui_mock.py` or mock mode | Yellow "MOCK" banner, title says "GUI Control — MOCK" | ✅ |

### 2.2 Confirm Dialog
| # | Test | Expected | Status |
|---|---|---|---|
| M3 | Place any order — dialog opens | Confirm button is greyed out for first 300ms | ✅ |
| M4 | Press Enter immediately on dialog open | Dialog cancels (Cancel is the default button, not Confirm) | ✅ |
| M5 | Wait 300ms then click Confirm | Button becomes clickable after arm delay | ✅ |
| M6 | Mock mode dialog | Yellow "MOCK" badge shown in dialog | ✅ |
| M7 | Prod mode dialog | Red "PROD" badge shown in dialog | ✅ |

### 2.3 BUY/SELL Direction Widget & Qty Validation
| # | Test | Expected | Status |
|---|---|---|---|
| M8 | Open manual order panel (option) | Qty label "Qty (BTC)", step 0.1; Price label "Price (BTC)", step 0.0001 | ✅ |
| M8b | Open manual order panel (fut/perp) | Qty label "Qty (USD)", step $10; Price label "Price (USD)", step $0.50 | ✅ |
| M9 | Click BUY → check dialog | Direction shows BUY (green), qty is positive | ✅ |
| M10 | Click SELL → check dialog | Direction shows SELL (red), qty is positive; wire message has negative qty | ✅ |
| M11 | Toggle BUY→SELL→BUY | Buttons are mutually exclusive, color updates correctly | ✅ |
| M12 | Set qty to 0, click Send | Blocked with "Quantity must be greater than zero" error before any other check | ✅ |
| M12b | Set price to 0, click Send | Blocked with "Price must be greater than zero" error | ✅ |
| M13 | Arrow-key step on qty spinbox (option) | Steps by 0.1 BTC | ✅ |
| M14 | Arrow-key step on price spinbox (option) | Steps by 0.0001 BTC; at 0.0050 up-arrow gives 0.0055 (tier boundary) | ✅ |

---

## 3. Sim Integration Tests (GUI + sim server)

### 3.1 Order Entry Guardrails
| # | Test | Expected | Status |
|---|---|---|---|
| S1 | Place BUY at price far above ask (>5% aggressive) | Hard reject — order blocked before dialog | ⬜ |
| S2 | Place BUY at price 2-5% above ask | Warn shown in dialog (amber text), can still confirm | ⬜ |
| S3 | Place BUY at price ≤ bid | No price-band warning (passive order) | ⬜ |
| S4 | Place SELL at price far below bid (>5%) | Hard reject | ⬜ |
| S5 | Place SELL at price ≥ ask | No warning (passive) | ⬜ |
| S6 | Place option order for >1 BTC qty | Blocked: qty coin cap exceeded | ⬜ |
| S7 | Place futures order with USD notional >1 BTC-equivalent | Blocked: qty coin cap exceeded | ⬜ |
| S8 | Place order with notional >$100k | Blocked: notional clip exceeded | ⬜ |
| S9 | Place multiple orders summing >$250k gross notional | Blocked on the order that would breach session limit | ⬜ |

### 3.2 TCP Disconnect — Quote Pull
| # | Test | Expected | Status |
|---|---|---|---|
| S10 | Quoter ON → kill sim server process → check GUI | GUI shows "Disconnected", quoter checkbox flips to OFF immediately | ⬜ |
| S11 | After S10: restart sim → GUI auto-reconnects | GUI reconnects with backoff, shows "Connected"; quoter state synced to server (OFF) | ⬜ |
| S12 | After S10: check `order_updates` log | All resting quotes show `OMS_ORDER_CANCELLED` triggered by server DMS (server-side backstop) | ⬜ |

### 3.3 GUI Close — Quote Pull ✅
| # | Test | Expected | Status |
|---|---|---|---|
| S13 | Quoter ON with live quotes → close GUI window | `send_blocking: flushed global-trade$false` in GUI log | ✅ Verified 2026-04-16 |
| S14 | Check `order_updates` after GUI close | All resting quotes show `OMS_ORDER_CANCELLED` within ~1s of close | ✅ Verified 2026-04-16 |

### 3.4 DMS (Dead Man's Switch) Timeout
| # | Test | Expected | Status |
|---|---|---|---|
| S15 | Quoter ON → leave GUI idle for 60s with no user interaction | Server fires DMS: "Quoter OFF from server" appears in GUI log | ⬜ |
| S16 | Check `order_updates` after DMS fires | All resting quotes cancelled | ⬜ |

### 3.5 Reconnect Backoff
| # | Test | Expected | Status |
|---|---|---|---|
| S17 | Quoter ON → kill sim → watch GUI logs | Reconnect attempts logged with increasing delays (500ms, 1s, 2s, 5s, 10s) | ⬜ |
| S18 | Restart sim after several reconnect attempts | `_reconnect_attempt` resets to 0 on connect; next disconnect starts from 500ms again | ⬜ |

---

## 4. Not Yet Implemented (Phase 3+)

| Feature | Notes |
|---|---|
| Ack timeout tracking | `ConnectionStateBus.note_order_sent/acked` wired but not yet used to trigger quote pull |
| Ref price staleness | `RefPrice.queried_at_monotonic` is query time only — no per-token data-arrival timestamp yet |
| USD price mode for option orders | Allow entering option price in USD; band check would convert via `spot_usd` before comparing against BTC bid/ask. `spot_usd` already available on `ManualOrderSender`. |
| ETH option tick tiers | Verify Deribit ETH option `up_to` threshold against API — currently using same 0.005 as BTC (unconfirmed) |
