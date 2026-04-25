"""Testes anti-regressao do mcp-server-basic.

Cobertura minima exigida pelo laboratorio:
  - allowlist de operacoes em compute
  - validacao de input (tipo, tamanho, controle)
  - fail-closed em divisao por zero e em entradas invalidas
  - golden path em compute e echo

Os testes exercitam o nucleo puro (safe_compute / safe_echo) — o wrapper
FastMCP @mcp.tool() apenas delega, entao testar o nucleo cobre a logica
de seguranca sem precisar subir transporte stdio.
"""
from __future__ import annotations

import pytest

from mcp_server_basic import (
    ALLOWED_OPERATIONS,
    MAX_ECHO_LEN,
    ToolExecutionError,
    safe_compute,
    safe_echo,
)


class TestSafeComputeGoldenPath:
    @pytest.mark.parametrize(
        "op, a, b, expected",
        [
            ("add", 2, 3, 5.0),
            ("sub", 10, 4, 6.0),
            ("mul", 3, 7, 21.0),
            ("div", 9, 2, 4.5),
            ("ADD", 1, 1, 2.0),  # case-insensitive
            ("  mul  ", 2, 4, 8.0),  # strip
        ],
    )
    def test_operacoes_permitidas(self, op, a, b, expected):
        assert safe_compute(op, a, b) == expected


class TestSafeComputeAllowlist:
    @pytest.mark.parametrize("op", ["pow", "mod", "eval", "exec", "", "__import__"])
    def test_operacao_fora_da_allowlist_e_rejeitada(self, op):
        with pytest.raises(ToolExecutionError, match="nao permitida"):
            safe_compute(op, 1, 1)

    def test_allowlist_publica_e_imutavel(self):
        assert ALLOWED_OPERATIONS == frozenset({"add", "sub", "mul", "div"})


class TestSafeComputeFailClosed:
    def test_divisao_por_zero_e_rejeitada(self):
        with pytest.raises(ToolExecutionError, match="divisao por zero"):
            safe_compute("div", 1, 0)

    @pytest.mark.parametrize("bad", ["1", None, [1], {}, True, False])
    def test_operando_nao_numerico_e_rejeitado(self, bad):
        with pytest.raises(ToolExecutionError):
            safe_compute("add", bad, 1)

    def test_operando_acima_do_limite_e_rejeitado(self):
        with pytest.raises(ToolExecutionError, match="excede limite"):
            safe_compute("add", 1e10, 1)

    def test_operation_nao_string_e_rejeitada(self):
        with pytest.raises(ToolExecutionError, match="deve ser string"):
            safe_compute(123, 1, 1)  # type: ignore[arg-type]

    @pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
    def test_nan_e_infinito_sao_rejeitados(self, bad):
        with pytest.raises(ToolExecutionError):
            safe_compute("add", bad, 1)


class TestSafeEcho:
    def test_eco_simples(self):
        assert safe_echo("ola mundo") == "ola mundo"

    def test_acentos_preservados(self):
        assert safe_echo("acao nao e operacao") == "acao nao e operacao"

    def test_tamanho_acima_do_limite_e_rejeitado(self):
        with pytest.raises(ToolExecutionError, match="excede"):
            safe_echo("x" * (MAX_ECHO_LEN + 1))

    @pytest.mark.parametrize("ch", ["\x00", "\x07", "\x1b", "\x7f"])
    def test_caractere_de_controle_e_rejeitado(self, ch):
        with pytest.raises(ToolExecutionError, match="controle"):
            safe_echo(f"hello{ch}world")

    def test_text_nao_string_e_rejeitado(self):
        with pytest.raises(ToolExecutionError, match="deve ser string"):
            safe_echo(123)  # type: ignore[arg-type]

    def test_whitespace_normal_permitido(self):
        s = "linha1\nlinha2\tcoluna"
        assert safe_echo(s) == s
