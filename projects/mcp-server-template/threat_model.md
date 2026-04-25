# Threat model — mcp-server-template

This is a **template**. It has no business logic, so the only thing this
threat model proves is that the three gates are wired up correctly. When you
copy this template into a new lab, you must extend each section with the
abuse paths specific to whatever your tool actually does.

## Scope

- **In-scope**: the two arguments accepted by `action(name, payload)` and the
  structured logs on `stderr`.
- **Out-of-scope**: the channel, host authentication, supply-chain attacks
  on the `mcp` SDK.

## Assets

| Asset            | What we're defending                                                                |
| ---------------- | ----------------------------------------------------------------------------------- |
| Integrity        | Only `ping` and `status` execute. No other code path is reachable.                  |
| Availability     | The process cannot be hung or OOM'd by a single call.                               |
| Log hygiene      | Logs cannot be poisoned by attacker-controlled control characters.                  |

---

## 1. Prompt injection

| #   | Abuse                                                              | Mitigation                                                                | Log on reject                                                          |
|-----|--------------------------------------------------------------------|---------------------------------------------------------------------------|------------------------------------------------------------------------|
| 1.1 | `name` is a directive disguised as data (`"eval"`, `"__import__"`) | Allowlist check **before** dispatch                                       | `WARNING :: action rejeitada: fora da allowlist (<repr>)`             |
| 1.2 | ANSI escape in `payload` (`"\x1b[31m"`) to forge log entries       | Reject any Unicode `C*` codepoint except `\n`, `\t`, space                | `WARNING :: action rejeitada: caractere de controle <repr>`           |

## 2. Overflow

| #   | Abuse                                              | Mitigation                                                                | Log on reject                                                          |
|-----|----------------------------------------------------|---------------------------------------------------------------------------|------------------------------------------------------------------------|
| 2.1 | Oversize `payload` (`"a" * 10_000_000`)            | `len(payload) <= MAX_PAYLOAD_LEN` (256)                                   | `WARNING :: action rejeitada: payload <n> > 256`                       |

## 3. Denial of service

| #   | Abuse                                              | Mitigation                                                                | Log on reject                                                          |
|-----|----------------------------------------------------|---------------------------------------------------------------------------|------------------------------------------------------------------------|
| 3.1 | Memory exhaustion via huge `payload`               | Covered by 2.1                                                            | (covered)                                                              |
| 3.2 | Log flood — many quickly-rejected calls            | **Not mitigated in this lab.** Deferred to `mcp-auth-lab`.                | n/a                                                                    |

## 4. Execução indevida (unauthorized execution)

| #   | Abuse                                              | Mitigation                                                                | Log on reject                                                          |
|-----|----------------------------------------------------|---------------------------------------------------------------------------|------------------------------------------------------------------------|
| 4.1 | `name` outside `{ping, status}`                    | Allowlist enforced as `frozenset` and checked at top of `safe_action`     | `WARNING :: action rejeitada: fora da allowlist (<repr>)`             |
| 4.2 | Dynamic dispatch (`getattr`, `eval`, `dict[...]`)  | Source-level invariant. Dispatch is a literal `if/elif`. PRs reverted.    | (n/a — invariant in source)                                            |
| 4.3 | Default branch returning a fallback                | The `else` raises `ToolExecutionError("invariante violada")`              | `ERROR :: action rejeitada: unreachable branch atingido (<repr>)`     |
| 4.4 | Wrong types for `name` / `payload`                 | `isinstance(..., str)` checked first                                      | `WARNING :: action rejeitada: name|payload nao e string`              |

---

## When you copy this template

Replace this entire section with the abuse paths specific to your tool. At
minimum, every new tool must answer:

1. **What does an attacker get if they smuggle prompt-injection content into
   each argument?** Document at least one row per argument under section 1.
2. **What's the largest payload your tool can accept without becoming a DoS
   surface?** Pick a number and write the constant; document it in section 2.
3. **What's the canonical "wrong action name" attack and how is it stopped?**
   Document the allowlist in section 4.

If your tool reaches outside the process (filesystem, network, subprocess),
add a section 5 ("Side effects") and treat it with the same discipline. The
absence of section 5 here is not an oversight — it's a property of the template.
