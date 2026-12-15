# fix-in-clipboard

A desktop helper that replaces the text in the clipboard with an LLM's rewrite of it, triggered by a keyboard shortcut.

## Language

**Prompt**:
A named rewrite the user can apply to clipboard text, such as "fix"; it carries an **Instruction** and may be bound to a **Shortcut**.
_Avoid_: Action, command, template

**Instruction**:
The user-editable text of a **Prompt** that tells the LLM what to do, such as "Fix grammar and spelling".
_Avoid_: Prompt text, user prompt

**Ground rules**:
The fixed rules sent with every **Instruction**: reply with only the rewritten text, keep the original language unless the **Instruction** asks for another, keep the formatting.
_Avoid_: System prompt, guardrails

**Provider**:
A configured LLM endpoint the text is sent to, either OpenAI-compatible (OpenAI, Open WebUI, LiteLLM) or Anthropic.
_Avoid_: Backend, gateway, connector

**Run**:
One press of a **Shortcut**: the clipboard text is sent to a **Provider** with a **Prompt** and is either replaced by the reply or left untouched on failure.
_Avoid_: Fix (that is a **Prompt**), job, request

**Original**:
The clipboard text as it was before the last successful **Run**, kept so **Undo** can restore it.
_Avoid_: Backup, previous text

**Undo**:
Putting the **Original** back into the clipboard.
_Avoid_: Revert, restore

**Shortcut**:
A desktop keyboard combination that applies one **Prompt** to the clipboard.
_Avoid_: Hotkey, keybinding, trigger
