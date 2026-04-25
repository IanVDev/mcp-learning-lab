"""mcp-server-basic — primeiro servidor MCP do laboratorio.

Expoe duas tools educativas que demonstram os tres pilares de seguranca
adotados pelo laboratorio:

  1. Allowlist explicita de operacoes (nada de eval, nada de despacho dinamico)
  2. Validacao estrita de inputs antes de qualquer execucao
  3. Fail-closed — qualquer violacao levanta ToolExecutionError e e logada

Tools:
  - safe_compute(operation, a, b): calculadora restrita a {add, sub, mul, div}
  - safe_echo(text): eco com limite de tamanho e bloqueio de caracteres de controle

Execucao:
    python -m projects.mcp_server_basic.server   # nao usado (modulo simples)
    python projects/mcp-server-basic/server.py   # inicia transporte stdio MCP
"""
from __future__ import annotations

import logging
import math
import sys
import unicodedata
from typing import Final

from mcp.server.fastmcp import FastMCP

LOG_FORMAT: Final[str] = "%(asctime)s [%(levelname)s] %(name)s :: %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT, stream=sys.stderr)
log = logging.getLogger("mcp-server-basic")

ALLOWED_OPERATIONS: Final[frozenset[str]] = frozenset({"add", "sub", "mul", "div"})
MAX_ECHO_LEN: Final[int] = 500
MAX_ABS_OPERAND: Final[float] = 1e9


class ToolExecutionError(ValueError):
    """Erro fail-closed: input rejeitado ou execucao bloqueada."""


def safe_compute(operation: str, a: float, b: float) -> float:
    """Calculadora restrita.

    Fail-closed: qualquer entrada fora do contrato levanta ToolExecutionError
    e e logada. Nao ha fallback nem coercao silenciosa.
    """
    if not isinstance(operation, str):
        log.warning("compute rejeitado: operation nao e string (%r)", type(operation))
        raise ToolExecutionError("operation deve ser string")

    op = operation.strip().lower()
    if op not in ALLOWED_OPERATIONS:
        log.warning("compute rejeitado: operacao fora da allowlist (%r)", operation)
        raise ToolExecutionError(
            f"operacao '{operation}' nao permitida. Allowlist: {sorted(ALLOWED_OPERATIONS)}"
        )

    for name, value in (("a", a), ("b", b)):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            log.warning("compute rejeitado: %s nao numerico (%r)", name, type(value))
            raise ToolExecutionError(f"{name} deve ser numerico")
        if not math.isfinite(value):
            log.warning("compute rejeitado: %s nao finito (%s)", name, value)
            raise ToolExecutionError(f"{name} deve ser finito (sem NaN/Infinity)")
        if abs(value) > MAX_ABS_OPERAND:
            log.warning("compute rejeitado: %s acima do limite (%s)", name, value)
            raise ToolExecutionError(f"{name} excede limite ({MAX_ABS_OPERAND})")

    if op == "add":
        result = a + b
    elif op == "sub":
        result = a - b
    elif op == "mul":
        result = a * b
    else:  # div — unica condicao com fail-closed adicional
        if b == 0:
            log.warning("compute rejeitado: divisao por zero")
            raise ToolExecutionError("divisao por zero")
        result = a / b

    log.info("compute ok :: op=%s a=%s b=%s -> %s", op, a, b, result)
    return float(result)


def safe_echo(text: str) -> str:
    """Eco com validacao estrita.

    Bloqueia tipos errados, tamanho excessivo e caracteres de controle (exceto
    espaco, tab e newline) para evitar exfiltracao via terminal/log injection.
    """
    if not isinstance(text, str):
        log.warning("echo rejeitado: text nao e string (%r)", type(text))
        raise ToolExecutionError("text deve ser string")

    if len(text) > MAX_ECHO_LEN:
        log.warning("echo rejeitado: tamanho %d excede %d", len(text), MAX_ECHO_LEN)
        raise ToolExecutionError(f"text excede {MAX_ECHO_LEN} caracteres")

    for ch in text:
        if ch in ("\n", "\t", " "):
            continue
        if unicodedata.category(ch).startswith("C"):
            log.warning("echo rejeitado: caractere de controle %r", ch)
            raise ToolExecutionError("text contem caractere de controle nao permitido")

    log.info("echo ok :: len=%d", len(text))
    return text


mcp = FastMCP("mcp-server-basic")


@mcp.tool()
def compute(operation: str, a: float, b: float) -> float:
    """Executa uma operacao aritmetica da allowlist sobre dois numeros.

    operation: uma de {add, sub, mul, div}
    a, b: numeros finitos com |x| <= 1e9
    Retorna: resultado em float. Levanta erro em caso de violacao.
    """
    return safe_compute(operation, a, b)


@mcp.tool()
def echo(text: str) -> str:
    """Retorna o texto recebido apos validacao (max 500 chars, sem controles)."""
    return safe_echo(text)


def main() -> None:
    log.info("iniciando mcp-server-basic via stdio")
    mcp.run()


if __name__ == "__main__":
    main()
