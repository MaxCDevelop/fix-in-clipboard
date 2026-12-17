# 07: One process at a time

**What to build:** Pressing a **Shortcut** while a **Run** or **Undo** is still under way is a **Refusal** with a notification, so two processes can't race and overwrite each other's results. The lock is released automatically if the process dies.

See spec: user story 24; Implementation Decisions: Lock.

**Blocked by:** 06

**Status:** ready-for-agent

- [ ] Per-user lock in the session runtime location, taken after configuration is loaded and before the clipboard is read
- [ ] Test: with the lock held, a **Run** is a **Refusal** (notification, exit 2, clipboard and **Originals** untouched)
- [ ] Test: with the lock held, an **Undo** is a **Refusal**
- [ ] Test: a lock left by a killed process does not block the next **Run**
