# mcp-server-basic

Primeiro servidor MCP do laboratório. Expõe duas tools educativas que demonstram
**allowlist + validação de input + fail-closed** — a base de segurança que todo
servidor seguinte deve herdar.

## Tools

### `compute(operation, a, b) -> float`

Calculadora restrita a uma allowlist fechada de quatro operações.

- **Allowlist**: `{add, sub, mul, div}` (case-insensitive, espaços ignorados)
- **Operandos**: numéricos (`int` ou `float`, mas **não** `bool`), com `|x| ≤ 1e9`
- **Fail-closed**: divisão por zero, operação fora da lista, operando inválido ou excessivo → `ToolExecutionError` + log `WARNING`

### `echo(text) -> str`

Eco com limite de 500 caracteres. Bloqueia caracteres de controle (categoria
Unicode `C*`) exceto `\n`, `\t` e espaço, para evitar terminal/log injection.

## Como rodar

A partir da raiz do repositório:

```bash
# testes
pytest projects/mcp-server-basic

# servidor (transporte stdio do MCP)
python projects/mcp-server-basic/mcp_server_basic.py
```

## Exemplo de log

```
2026-04-24 21:42:10 [INFO] mcp-server-basic :: iniciando mcp-server-basic via stdio
2026-04-24 21:42:11 [INFO] mcp-server-basic :: compute ok :: op=add a=2 b=3 -> 5.0
2026-04-24 21:42:12 [WARNING] mcp-server-basic :: compute rejeitado: operacao fora da allowlist ('pow')
2026-04-24 21:42:13 [WARNING] mcp-server-basic :: compute rejeitado: divisao por zero
```

## Threat model

Veja [`threat_model.md`](./threat_model.md) — abuso provável, mitigação aplicada e o que é logado.

## Anatomia do código

- `mcp_server_basic.py` separa **núcleo puro** (`safe_compute`, `safe_echo`) da **camada MCP** (`@mcp.tool()`).
  Os testes exercitam o núcleo diretamente — não há dependência do transporte stdio.
- Constantes (`ALLOWED_OPERATIONS`, `MAX_ECHO_LEN`, `MAX_ABS_OPERAND`) são `Final` e expostas
  para inspeção em testes e auditoria.
