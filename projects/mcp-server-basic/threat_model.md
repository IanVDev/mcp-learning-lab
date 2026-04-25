# Threat model — mcp-server-basic

A **non-deterministic adversarial source** (the LLM, possibly carrying upstream
prompt injection) calls these tools. The threat model is grouped into four
families. Each row lists: the abuse, the in-code mitigation, and the log line
emitted on rejection.

The reference server has no network, disk, or subprocess access. That eliminates
entire classes of vectors — but the categories below remain plausible and are
the bar every future tool in this lab must clear.

## Scope

- **In-scope**: arguments arriving from the MCP client; execution of `compute`
  and `echo`; structured logs on `stderr`; static tool/argument descriptions
  returned to the LLM during capability negotiation.
- **Out-of-scope**: confidentiality of the channel (assumed trusted — local
  `stdio`); authentication of the client (delegated to the host, e.g. Claude
  Desktop); supply-chain attacks on the `mcp` SDK itself.

## Assets

| Asset            | What we're defending                                                                |
| ---------------- | ----------------------------------------------------------------------------------- |
| Integrity        | Only the four allowlisted operations execute. No code path outside `if/elif`.       |
| Availability     | The process cannot be hung, OOM'd, or CPU-starved by a single tool call.            |
| Log hygiene      | Audit logs cannot be poisoned by attacker-controlled bytes (ANSI, NUL, BEL, ESC).   |
| Capability honesty| Tool descriptions returned to the model are static, reviewed, and never reflect attacker input. |

---

## 1. Prompt injection

The LLM is the adversary *and* the legitimate caller. Anything it puts in `operation` or `text` may be content it was told to insert by an upstream attacker (a poisoned web page, an email, a document the model was summarizing).

| #   | Abuse                                                                                    | Mitigation                                                                                          | Log on reject                                                                              |
|-----|------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------|
| 1.1 | Argument is a directive disguised as data: `compute("eval", 1, 1)`, `compute("__import__", 1, 1)` | Allowlist check **before** any dispatch (`op not in ALLOWED_OPERATIONS` → reject)               | `WARNING :: compute rejeitado: operacao fora da allowlist (<repr>)`                       |
| 1.2 | ANSI escape sequence in `text` (`"\x1b[31mred"`) trying to forge log entries / overwrite terminal output read by an operator | Reject any codepoint in Unicode category `C*` (control), with a small whitelist (`\n`, `\t`, space) | `WARNING :: echo rejeitado: caractere de controle <repr>`                                  |
| 1.3 | Log injection via newline-stuffed payloads to fake additional `[INFO]` lines             | Same control-char check; `\n` is allowed but the payload is logged with `len=` and `repr` only — no raw splat into f-strings beyond the validated value | `WARNING :: echo rejeitado: caractere de controle <repr>` (when escapes mixed in)         |
| 1.4 | Tool-poisoning (the LLM is misled by malicious tool descriptions during discovery)       | Tool docstrings are static literals in `mcp_server_basic.py`. They never include user-supplied or runtime data. | (n/a — invariant in source)                                                                |

**Why no sanitization-then-allow.** We don't try to "clean" the input and proceed; we reject it. Sanitization is undecidable for the open set of bypasses the model can synthesize.

---

## 2. Overflow

| #   | Abuse                                                                            | Mitigation                                                                                         | Log on reject                                                                |
|-----|----------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| 2.1 | Numeric overflow / loss-of-precision (`compute("mul", 1e308, 1e308)`)            | `abs(value) <= 1e9` for every numeric operand, checked **before** the arithmetic                    | `WARNING :: compute rejeitado: <a|b> acima do limite (<value>)`             |
| 2.2 | String / log overflow (`echo("a" * 10_000_000)`)                                 | `len(text) <= 500`, checked before any iteration                                                    | `WARNING :: echo rejeitado: tamanho <n> excede 500`                          |
| 2.3 | Type confusion: `compute("add", True, 1)` (Python: `True` is `int`, would pass `isinstance(int)`) | Explicit `isinstance(value, bool)` rejection *before* the numeric check                            | `WARNING :: compute rejeitado: <a|b> nao numerico (<class 'bool'>)`          |
| 2.4 | NaN / Infinity smuggled via JSON (`{"a": NaN}`)                                  | Explicit `math.isfinite(value)` check — rejects `nan`, `inf`, `-inf` before bound check (since `nan > 1e9` is `False`, the bound check alone is unsafe) | `WARNING :: compute rejeitado: <a|b> nao finito (<value>)`                  |

---

## 3. Denial of service

| #   | Abuse                                                                            | Mitigation                                                                                         | Log on reject                                                                |
|-----|----------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| 3.1 | Memory exhaustion via huge `text` argument                                       | `MAX_ECHO_LEN = 500` (covered by 2.2)                                                              | (covered by 2.2)                                                             |
| 3.2 | CPU starvation: arbitrarily long arithmetic                                      | Arithmetic is constant-time on bounded operands. No loops, no recursion, no `**` (exponentiation). | (n/a — invariant in source)                                                  |
| 3.3 | Process crash via `ZeroDivisionError`                                            | Explicit `b == 0` check on `div` before the operation                                              | `WARNING :: compute rejeitado: divisao por zero`                             |
| 3.4 | Log flood — many quickly-rejected calls                                          | **Not mitigated in this lab.** Single rejection is `len(repr(...))` bounded, but the lab does not rate-limit. Documented as a gap; deferred to `mcp-auth-lab`. | n/a                                                                          |
| 3.5 | Deeply nested or oversized JSON payloads                                         | Out-of-process: `mcp` SDK + JSON-RPC layer enforce framing. We do not parse JSON ourselves.        | n/a                                                                          |

---

## 4. Execução indevida (unauthorized execution)

The single biggest sin in MCP server code is dispatching to something the
designer didn't enumerate. This whole category exists to prove we don't.

| #   | Abuse                                                                            | Mitigation                                                                                         | Log on reject                                                                |
|-----|----------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| 4.1 | Operation not on the allowlist (`pow`, `mod`, `eval`, `__import__`)              | `frozenset({"add", "sub", "mul", "div"})` checked at the top of `safe_compute`                     | `WARNING :: compute rejeitado: operacao fora da allowlist (<repr>)`         |
| 4.2 | Dynamic dispatch attempt — anything that would let `operation` reach `getattr`, `globals()`, `operator.__dict__`, or `eval` | Source-level invariant: dispatch is a literal `if/elif` block. No reflection. Reviewed at PR time. | (n/a — invariant in source)                                                  |
| 4.3 | Side-effecting fallback ("if I don't recognize the op, default to add")          | Fallback path raises `ToolExecutionError`. There is no `else: return ...`.                         | `WARNING :: compute rejeitado: operacao fora da allowlist (<repr>)`         |
| 4.4 | Wrong type for `operation` itself (e.g. a list) hoping for type coercion         | `isinstance(operation, str)` checked first                                                         | `WARNING :: compute rejeitado: operation nao e string`                      |

---

## Invariants (source-level properties)

These cannot be expressed as a runtime check; they're enforced by code review:

- **No dynamic dispatch.** No `getattr`, no `eval`, no `exec`, no `globals()[op]`, no `operator.__dict__[op]`, no `subprocess`, no `importlib`.
- **No side effects.** `safe_compute` and `safe_echo` are pure functions of their arguments — the only effect is the `stderr` log line.
- **Typed errors.** All rejections raise `ToolExecutionError` (a `ValueError` subclass). Nothing is swallowed; nothing is returned with an error sentinel.
- **Static tool descriptions.** Docstrings on `@mcp.tool()` functions are literal strings. They never reflect runtime data back to the model.

The test suite covers every numbered row above that has a runtime mitigation
(rows marked with "n/a" are invariants enforced by review, not tests).

---

## Known limitations (deferred)

These are acknowledged gaps, scoped to specific future labs so they don't pollute the reference:

| Gap                                                                            | Where it gets fixed                              |
| ------------------------------------------------------------------------------ | ------------------------------------------------ |
| No rate limit / per-session quota                                              | `mcp-auth-lab` (3.4)                             |
| No filesystem/network operations to defend against                             | `mcp-resources-lab` will introduce path-traversal guards |
| Log format is not signed — operator must trust local `stderr`                  | Candidate integration with `orbit-engine`         |

Documenting gaps is part of the contract: a reference is only useful if you can see exactly what it doesn't cover.
