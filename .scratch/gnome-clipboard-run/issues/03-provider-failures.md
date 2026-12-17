# 03: Provider failures

**What to build:** When the **Provider** can't deliver a reply, the **Run** is a **Failure**: the clipboard is untouched and a notification names the cause (timeout, authentication error, rate limit, server error, malformed response, unreachable endpoint). The timeout is configurable.

See spec: user stories 20, 22, 23; Implementation Decisions: Provider client (`ProviderError`), Run sequence, Defaults.

**Blocked by:** 02

**Status:** resolved

- [x] Configurable timeout, default 30 s; a slow fake server triggers a **Failure** and the process exits instead of hanging
- [x] HTTP 401, 429 and 500 from the fake server each produce a **Failure** with a notification naming the cause
- [x] Malformed JSON and an unreachable endpoint each produce a **Failure**
- [x] In every case: clipboard untouched, exit 1, API key never printed

## Comments

- 2026-12-17: Implemented in commit be77d88; acceptance tests pass. Marked resolved.
