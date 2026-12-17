# fix-in-clipboard

A desktop helper that replaces the text in the clipboard with an LLM's rewrite of it, triggered by a keyboard shortcut.

## Language

**Prompt**:
A named rewrite the user can apply to clipboard text, such as "fix"; it carries an **Instruction** and may be bound to a **Shortcut**. Unbinding a **Prompt**'s **Shortcut** frees that key combination for other programs; until it is bound again, the **Prompt** can't be applied.
_Avoid_: Action, command, template

**Instruction**:
The user-editable text of a **Prompt** that tells the LLM what to do, such as "Fix grammar and spelling".
_Avoid_: Prompt text, user prompt

**Ground rules**:
The fixed rules sent with every **Instruction**: reply with only the rewritten text, keep the original language unless the **Instruction** asks for another, keep the formatting.
_Avoid_: System prompt, guardrails

**Provider**:
The one LLM endpoint the text is sent to, either OpenAI-compatible (OpenAI, Open WebUI, LiteLLM) or Anthropic. Only one **Provider** is configured at a time; switching means replacing it.
_Avoid_: Backend, gateway, connector

**Model**:
The one LLM, served by a **Provider**, that every **Run** uses; there is exactly one, no matter which **Prompt** is applied.
_Avoid_: Engine, default model (there is no other kind)

**Run**:
Applying the **Prompt** bound to a pressed **Shortcut**: the clipboard text is sent to the **Model** with that **Prompt**. Unless it is a **Refusal**, a **Run** ends in one of three ways:
- **Success**: the reply differs from the clipboard text and is usable; it replaces the clipboard text and the clipboard text before it becomes an **Original**.
- **Nothing to change**: the reply is the same as the clipboard text; the clipboard is untouched and the user is told "nothing to change". This is not a failure.
- **Failure**: the **Provider** can't be reached or returns an error, or the reply is unusable (empty, or wrapped in commentary such as "Here's the corrected text:"); the clipboard is untouched and the user is told why.
_Avoid_: Fix (that is a **Prompt**), job, request

**Refusal**:
A **Run** or **Undo** that stops before anything is sent or changed: the clipboard is empty, holds an image or holds too much text, another **Run** or **Undo** is still under way, or (for **Undo**) there is no **Original** to restore. The clipboard is untouched and the user is told why. A **Refusal** is neither a **Failure** nor "nothing to change".
_Avoid_: Rejection, error, failure (a **Failure** happens after the text was sent)

**Original**:
The clipboard text as it was before a successful **Run**. **Originals** pile up, newest on top, so **Undo** can step back through several **Runs**. All of them are discarded once the clipboard no longer holds the reply of the newest successful **Run** (for example, because the user copied something else). **Originals** last only for the current login session: logging out or restarting discards them.
_Avoid_: Backup, previous text

**Undo**:
Putting the newest **Original** back into the clipboard and discarding it, so the next **Undo** steps back one more **Run**. An **Undo** can't be reversed: there is no going forward again.
_Avoid_: Revert, restore

**Shortcut**:
A desktop keyboard combination that starts fix-in-clipboard, either to perform a **Run** of one **Prompt** or to **Undo**.
_Avoid_: Hotkey, keybinding, trigger
