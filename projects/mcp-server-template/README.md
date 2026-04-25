# mcp-server-template

Minimal skeleton for a new MCP tool. **Copy this directory** to start a new
lab — don't fork `mcp-server-basic`, which carries example logic you don't want.

The template has no business logic on purpose. What it has is the contract
every tool in this repository must honour:

1. **Allowlist** — operation names live in a `frozenset` checked before dispatch.
2. **Validation** — type, size, and content of every argument, before dispatch.
3. **Fail-closed** — every rejection raises `ToolExecutionError` and emits a `WARNING`.

If you keep that contract, the gates inherited from this template still hold.
If you break it (dynamic dispatch, silent fallback, unbounded input), every
guarantee in `SECURITY.md` evaporates for your lab.

## What's in here

```
mcp-server-template/
├── README.md                  # this file
├── mcp_server_template.py     # FastMCP wrapper + safe_action template
├── threat_model.md            # template threat model with placeholders to fill
└── tests/
    ├── conftest.py
    └── test_server.py         # one anti-regression test covering the three gates
```

## Run it

```bash
# from the repo root, with the venv active
pytest projects/mcp-server-template

# or start the server (stdio transport)
python projects/mcp-server-template/mcp_server_template.py
```

The included `action` tool returns `"pong"` for `ping` and `"ok"` for
`status`. That's it. It's the smallest payload that still proves the gates
work end-to-end.

## How to use it

1. Copy the directory: `cp -r projects/mcp-server-template projects/mcp-<your-lab>`.
2. Rename `mcp_server_template.py` to `mcp_server_<your_lab>.py` (Python module names use underscores).
3. Update the `from mcp_server_template import ...` line in `tests/test_server.py` to match.
4. Rename the `FastMCP("mcp-server-template")` instance to your lab's name.
5. Replace `ALLOWED_ACTIONS` with your real action names.
6. Replace the `if/elif` block in `safe_action` with your real handlers — one
   branch per action, no default that "tries something reasonable".
7. Re-derive bounds: pick the right `MAX_*` constants for your inputs and
   write them as `Final` module-level constants.
8. Open `threat_model.md` and replace each section with abuse paths specific
   to your tool. The template's threat model is a placeholder, not a finished
   document.
9. Add a rejection test for every gate you introduce. The existing tests
   prove the *template's* gates — your additions prove yours.

## What you must not do

- Replace `if/elif` dispatch with `getattr`, `eval`, `dict[name]`,
  `operator.__dict__[op]`, or any other dynamic resolution.
- Catch `ToolExecutionError` to "smooth over" rejections.
- Add an `else` branch that returns a default value.
- Log raw user input without bounding its length and rejecting control
  characters first.
- Skip the threat model because "the gates are obvious".

The reference implementation in `mcp-server-basic` is the example of how the
template grows when the tool actually does something. Read it before you
build a new lab.
