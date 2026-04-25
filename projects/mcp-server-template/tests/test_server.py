"""Anti-regression test for the template's three gates.

One test class, parameterized to cover the three gates the template promises:

    Gate 1 (type)       — non-string arguments are rejected
    Gate 2 (allowlist)  — actions outside ALLOWED_ACTIONS are rejected
    Gate 3 (bounds)     — oversize payload and control chars are rejected

If this test ever goes red, the template's contract is broken. Do not skip it.
A single golden-path case is included so a refactor cannot accidentally break
the happy path while leaving the rejections green.
"""
from __future__ import annotations

import pytest

from mcp_server_template import (
    ALLOWED_ACTIONS,
    MAX_PAYLOAD_LEN,
    ToolExecutionError,
    safe_action,
)


class TestTemplateGates:
    def test_golden_path(self):
        assert safe_action("ping", "hello") == "pong"
        assert safe_action("status", "") == "ok"

    @pytest.mark.parametrize(
        "name, payload, match",
        [
            # Gate 2 — allowlist
            ("delete", "x", "nao permitida"),
            ("eval", "x", "nao permitida"),
            ("__import__", "x", "nao permitida"),
            ("", "x", "nao permitida"),
            # Gate 1 — type
            (123, "x", "name deve ser string"),
            ("ping", 123, "payload deve ser string"),
            # Gate 3 — bounds and content
            ("ping", "a" * (MAX_PAYLOAD_LEN + 1), "excede"),
            ("ping", "hi\x07world", "controle"),
            ("ping", "hi\x1b[31mred", "controle"),
        ],
    )
    def test_rejection_paths(self, name, payload, match):
        with pytest.raises(ToolExecutionError, match=match):
            safe_action(name, payload)

    def test_allowlist_is_immutable_and_explicit(self):
        # The allowlist must be a frozenset of literal strings.
        # Any change here is a contract change and demands a PR + threat-model update.
        assert isinstance(ALLOWED_ACTIONS, frozenset)
        assert ALLOWED_ACTIONS == frozenset({"ping", "status"})
