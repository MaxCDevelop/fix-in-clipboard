# 08: Setup and configuration errors

**What to build:** Setting up takes a minute and mistakes are obvious. `list` shows the **Prompts** and the **Provider** with its **Model**, never secrets. `shortcuts` prints the exact command line to bind for each **Prompt** and for **Undo**, with brief GNOME Settings steps. The API key can come from a named environment variable. The configuration is validated up front, and errors name the offending key on stderr and in a notification.

See spec: user stories 15, 34–37; Implementation Decisions: Shape (`list`, `shortcuts`), Configuration, Logging.

**Blocked by:** 02

**Status:** resolved

- [x] `list` prints **Prompts** and the **Provider** kind and **Model**; API keys never appear
- [x] `shortcuts` prints one command line per **Prompt** plus one for **Undo**, with GNOME Settings instructions; it writes no keybindings
- [x] `api_key_env` reads the key from the named environment variable; a missing variable is a configuration error
- [x] Validation errors (missing `[provider]`, missing API key, unknown **Prompt** name, unknown provider kind, bad types) name the key, exit 1, and notify
- [x] There is no per-**Prompt** **Provider** or model option

## Comments

- 2026-12-17: Implemented in commit 405fbe8 (review fixes in 443c321); acceptance tests pass. Marked resolved.
