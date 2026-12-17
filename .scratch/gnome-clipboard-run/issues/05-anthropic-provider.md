# 05: Anthropic Provider

**What to build:** The same **Run** works when the configured **Provider** has `kind = "anthropic"`, using the Messages API with a **Model** and API key. The wire format is isolated from the OpenAI-compatible one.

See spec: user stories 14, 39; Implementation Decisions: Provider client.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] Configuration accepts an Anthropic `[provider]` (kind, model, API key; base URL overridable for tests)
- [ ] **Ground rules** go in the system field; **Instruction** plus delimited text in the user message
- [ ] Tested against a local fake Messages API server: a successful **Run** replaces the clipboard text
- [ ] Adding this kind touches no clipboard or **Undo** code
