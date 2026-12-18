# Spec: Fast mode (copy, Run and paste in one Shortcut)

Status: needs-triage

> Draft seed. Flesh out with `/grill-with-docs` before writing issues.

## Feature request (as given)

A setting that turns a **Run** into one step: copy the currently selected text, send it with the default **Prompt**, and paste the reply over the selection. Turned on with a flag in the configuration, for example `fast_mode = true`.

## Problem Statement

Today a **Run** needs three manual steps around the **Shortcut**: select and copy, press the **Shortcut**, then paste. For the most common case (fix the text I just wrote), copy and paste are pure overhead.

## Rough idea

1. User selects text and presses the **Shortcut**.
2. fix-in-clipboard simulates copy, reads the clipboard, performs the **Run** as today.
3. On **Success** it simulates paste, so the reply replaces the selection.

## Conflicts with existing decisions

- **ADR 0001** rejects simulating Ctrl+C/Ctrl+V: on Wayland this needs `ydotool`/`uinput` (root or extra setup), copy is a different key combination in terminals (Ctrl+Shift+C), and focus can move while the LLM answers, so the reply could be pasted into the wrong window. The spec's Out of Scope repeats this. Fast mode needs either a superseding ADR or an approach that avoids those problems.
- **GLOSSARY**: there is no "default **Prompt**". Every **Prompt** has its own **Shortcut**. The term needs defining or dropping.

## Open questions for grilling

- Supersede ADR 0001, or add fast mode as an opt-in exception with its own ADR?
- How are keystrokes simulated: `ydotool`, `wtype`, the `uinput` kernel module, a GNOME Shell extension, the XDG RemoteDesktop portal? What setup does each need, and is it acceptable?
- Global flag or per **Prompt**? If global, what is "the default **Prompt**"? If per **Prompt**, is it `[prompts.fix] fast = true`?
- Copy key: how do we handle terminals (Ctrl+Shift+C/V)? Use the PRIMARY selection instead of copying?
- Focus safety: how do we make sure the paste lands in the same window? What happens if focus changed: paste anyway, skip the paste and leave the reply in the clipboard, notify?
- How do **Nothing to change**, **Failure** and **Refusal** behave: no paste at all?
- What happens to the user's clipboard: is the text they had before the simulated copy restored after the paste, or lost?
- How does this fit **Originals** and **Undo**: does **Undo** also paste back, or only restore the clipboard?
- Is the modifier from the **Shortcut** still held when we send Ctrl+C (Super+Ctrl+C problems)? Do we wait for key release?
- Does this need a new glossary term (such as "Fast Run") instead of overloading **Run**?
- On Windows (see `.scratch/windows-support/`), simulated keys are easy (`SendInput`). Does fast mode ship there first?

## Out of Scope (proposed, to confirm)

- Changing the default behaviour: without the flag, a **Run** works exactly as today.
