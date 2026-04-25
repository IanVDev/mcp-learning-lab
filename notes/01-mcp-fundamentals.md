# 01 — Fundamentos de MCP

Notas livres do curso oficial da Anthropic. Servem de mapa mental, não de documentação.

## O que é MCP

**Model Context Protocol** é um protocolo aberto (JSON-RPC 2.0) que padroniza como
LLMs consomem contexto e executam ações. Em vez de cada integração ser feita à mão,
um **servidor MCP** expõe três tipos de capabilities:

| Capability   | O que é                                              | Exemplo no laboratório         |
|--------------|------------------------------------------------------|--------------------------------|
| **Tools**    | Funções executáveis que o modelo pode chamar         | `compute`, `echo`              |
| **Resources**| Dados read-only que o modelo pode ler                | (a vir em `mcp-resources-lab`) |
| **Prompts**  | Templates parametrizados que o usuário pode invocar  | (a vir em `mcp-prompts-lab`)   |

## Componentes

```
[ Host MCP ]  <--stdio/sse-->  [ Servidor MCP ]
  ex: Claude Desktop             ex: mcp-server-basic
```

- **Host**: aplicação que hospeda o LLM e a sessão (Claude Desktop, IDE, agente custom).
- **Cliente**: parte do host que falar JSON-RPC com cada servidor.
- **Servidor**: processo que expõe capabilities. Pode rodar local (stdio) ou remoto (SSE/HTTP).

## Transportes

- **stdio**: processo filho lançado pelo host; comunicação por stdin/stdout. **Default para dev local.**
- **SSE/HTTP**: para servidores remotos. Exige autenticação (OAuth 2.1 no spec atual).

O servidor `mcp-server-basic` usa stdio — é o caminho mais curto para testar e o que o
Claude Desktop espera por padrão na entrada `mcpServers` do `claude_desktop_config.json`.

## Por que separar núcleo puro de wrapper MCP

No `mcp_server_basic.py`, `safe_compute` e `safe_echo` são **funções puras**, e os
decorators `@mcp.tool()` apenas as expõem. Isso permite:

1. **Testar a lógica de segurança sem subir o transporte** — pytest chama direto.
2. **Reutilizar o núcleo em outro contexto** (CLI, outro servidor) sem arrastar o framework.
3. **Auditoria mais fácil** — toda a allowlist e validação fica num lugar só, sem mistura.

## Os três pilares de segurança que o lab impõe

1. **Allowlist explícita** — `frozenset({...})` checada antes de qualquer despacho. Nunca `eval`, nunca `getattr` por string.
2. **Validação estrita** — tipo, tamanho, conteúdo. Inclusive bloquear `bool` quando se espera número (lembrete: `True` é `int` em Python).
3. **Fail-closed** — erro tipado (`ToolExecutionError`), logado em `WARNING`, nunca degradação silenciosa.

Esses três pilares são a porta de entrada de **todo** projeto novo no laboratório.

## Próximos tópicos a estudar

- Resources com `list_resources` / `read_resource` e proteção contra path traversal.
- Prompts versionados (semver?) e o que muda no UX do host.
- Cliente MCP em Python — qual o equivalente do `FastMCP` para o lado consumidor.
- OAuth 2.1 do spec MCP remoto: escopos por tool, não só por servidor.
