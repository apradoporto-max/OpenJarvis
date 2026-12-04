# Configuração segura para uso pessoal

Guia (em português) para dar ao assistente acesso a arquivos, navegador e,
opcionalmente, shell, sem expor o seu computador. Arquivos de exemplo:

- `configs/openjarvis/examples/safe-personal-windows.toml`
- `configs/openjarvis/examples/safe-personal-capabilities.json`

## Por que isto importa

Os padrões do OpenJarvis são permissivos:

- `security.allowed_dirs` vazio significa **qualquer pasta**.
- `security.capabilities.default_deny` é `false`: agentes sem política têm todas as permissões.
- `shell_exec` roda com `shell=True`, com os seus privilégios, e **não** respeita `allowed_dirs` nem o bloqueio de arquivos sensíveis. A única proteção é a confirmação interativa.
- Páginas e arquivos lidos podem trazer instruções escondidas (injeção de prompt).

## Como aplicar

1. Crie a pasta `C:\Users\SEU_USUARIO\JarvisWorkspace` e ponha lá só o que o assistente precisa.
2. Copie `safe-personal-windows.toml` para `%USERPROFILE%\.openjarvis\config.toml` e troque `SEU_USUARIO`.
3. Copie `safe-personal-capabilities.json` para `%USERPROFILE%\.openjarvis\capabilities.json`.
4. Se quiser que o assistente grave arquivos, remova `file:write` da lista `deny`, adicione `file_write` em `tools.enabled` e mantenha `allowed_dirs` apertado.

## Regras de ouro

- **Shell desligado** por padrão. Se precisar, rode o OpenJarvis dentro de WSL2, Docker, Windows Sandbox ou uma conta de usuário separada do Windows, e só então inclua `shell_exec` em `tools.enabled` e remova `code:execute` do `deny`.
- Nunca aprove um comando sem ler. Desconfie de `curl`/`Invoke-WebRequest`, `del`/`rm -r`, `reg`, `powershell -enc` e de qualquer caminho fora da pasta de trabalho.
- Navegador: use o perfil limpo e headless do Playwright; nunca o seu Chrome logado.
- Mantenha chaves de API fora de `allowed_dirs`.
- Servidor sempre em `127.0.0.1`; fora disso, use chave de API e firewall.
- Revise o log de auditoria (`audit.db`) de vez em quando.

## Limites

O perfil `shared` ativa `default_deny`; sem o arquivo de política, as ferramentas
são negadas. Esta configuração é um ponto de partida, não uma garantia: o
isolamento real do shell vem do WSL2/Docker/conta separada.
