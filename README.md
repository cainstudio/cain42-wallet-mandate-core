# Wallet Mandate Core (Open Core)

Spend/authority mandates for AI agents (A75-022/048 theme). Issue mandates with amount caps, merchant/category allowlists, TTL, max uses; authorize/revoke with audit.

Apache-2.0. CAIN-42 STATUS: AGI NOT ESTABLISHED · RSI EXPERIMENTAL.

## Security fixes, 23 December 2026

**Status: fixed by CAIN, not independently verified.**

**Problem.** A NaN amount, or a NaN or infinite maximum, was authorized. CAIN found this in Stage 25.38 while checking similar packages.

**Change.** Maximums and amounts must be finite numbers. A mandate with a merchant or category allowlist now refuses a request that leaves that field out. **Limit:** `max_amount` applies to each payment, not the total. Three payments of 9 pass under a limit of 10 unless `max_uses` is set.

The tests in `tests/test_stage25_38.py` are CAIN's own. Passing them does not show that this package is secure.
