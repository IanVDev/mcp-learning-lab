"""mcp-server-template — minimal skeleton for a new MCP tool.

This file has no business logic on purpose. It demonstrates the three
non-negotiable gates every tool in this lab must pass through:

    1. Allowlist     — operation name must be in ALLOWED_ACTIONS
    2. Validation    — every argument is type-, size-, and content-checked
    3. Fail-closed   — every rejection raises ToolExecutionError + WARNING log

To use this template:

    1. Copy this directory to projects/<your-lab>/
    2. Replace ALLOWED_ACTIONS with your real action names
    3. Replace the `if/elif` block in `safe_action` with your real handlers
    4. Add a row to threat_model.md for every new abuse path
    5. Add a rejection test for every new gate

Do NOT:

    - Replace the if/elif with getattr / eval / dict dispatch
    - Catch ToolExecutionError silently
    - Add a default branch that "tries something reasonable"
    - Log raw user input without bounding its length
"""
from __future__ import annotations

import logging
import sys
import unicodedata
from typing import Final

from mcp.server.fastmcp import FastMCP

LOG_FORMAT: Final[str] = "%(asctime)s [%(levelname)s] %(name)s :: %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT, stream=sys.stderr)
log = logging.getLogger("mcp-server-template")

ALLOWED_ACTIONS: Final[frozenset[str]] = frozenset({"ping", "status"})
MAX_PAYLOAD_LEN: Final[int] = 256


class ToolExecutionError(ValueError):
    """Erro fail-closed: input rejeitado ou execucao bloqueada."""


def safe_action(name: str, payload: str) -> str:
    """Template handler. Replace the if/elif body with your real logic.

    The validation block above the dispatch is the contract — keep it.
    """
    # --- Gate 1: type checks ---------------------------------------------
    if not isinstance(name, str):
        log.warning("action rejeitada: name nao e string (%r)", type(name))
        raise ToolExecutionError("name deve ser string")
    if not isinstance(payload, str):
        log.warning("action rejeitada: payload nao e string (%r)", type(payload))
        raise ToolExecutionError("payload deve ser string")

    # --- Gate 2: allowlist -----------------------------------------------
    action = name.strip().lower()
    if action not in ALLOWED_ACTIONS:
        log.warning("action rejeitada: fora da allowlist (%r)", name)
        raise ToolExecutionError(
            f"action '{name}' nao permitida. Allowlist: {sorted(ALLOWED_ACTIONS)}"
        )

    # --- Gate 3: input bounds + content ----------------------------------
    if len(payload) > MAX_PAYLOAD_LEN:
        log.warning("action rejeitada: payload %d > %d", len(payload), MAX_PAYLOAD_LEN)
        raise ToolExecutionError(f"payload excede {MAX_PAYLOAD_LEN} caracteres")

    for ch in payload:
        if ch in ("\n", "\t", " "):
            continue
        if unicodedata.category(ch).startswith("C"):
            log.warning("action rejeitada: caractere de controle %r", ch)
            raise ToolExecutionError("payload contem caractere de controle")

    # --- Dispatch (literal if/elif — never getattr / eval / dict) --------
    if action == "ping":
        result = "pong"
    elif action == "status":
        result = "ok"
    else:  # unreachable: allowlist already filtered it. Kept as belt-and-suspenders.
        log.error("action rejeitada: unreachable branch atingido (%r)", action)
        raise ToolExecutionError("invariante violada: action nao tratada")

    log.info("action ok :: name=%s payload_len=%d -> %s", action, len(payload), result)
    return result


mcp = FastMCP("mcp-server-template")


@mcp.tool()
def action(name: str, payload: str) -> str:
    """Executa uma acao da allowlist sobre um payload validado.

    name: uma de {ping, status}
    payload: string com no maximo 256 caracteres, sem caracteres de controle
    Retorna: string com o resultado. Levanta erro em caso de violacao.
    """
    return safe_action(name, payload)


def main() -> None:
    log.info("iniciando mcp-server-template via stdio")
    mcp.run()


if __name__ == "__main__":
    main()
