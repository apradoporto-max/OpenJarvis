# Guia rápido: instalar o OpenJarvis no Windows e ativar o "Jarvis"

Guia curto, em português simples. Baseado nos arquivos do repositório (`deploy/windows/install.ps1`, `docs/getting-started/windows-native.md`, `configs/openjarvis/prompts/personas/jarvis.md`). Eu não testei no seu Windows; se algo der erro, copie a mensagem e me mande.

## O que você precisa antes

- Windows 10 (versão 1809 ou mais nova) ou Windows 11.
- **Python 3.11, 3.12 ou 3.13** (o 3.14 ainda não funciona). Baixe em python.org e marque "Add Python to PATH" na instalação.
- **Git** instalado (git-scm.com).
- Uns **5 GB livres** no disco e internet para baixar o modelo (~1,5 GB).

Para conferir, abra o PowerShell (menu Iniciar, digite "PowerShell") e rode:

```powershell
python --version
git --version
```

## Passo 1: rodar o instalador

No PowerShell, cole:

```powershell
irm https://open-jarvis.github.io/OpenJarvis/install.ps1 | iex
```

Ele faz tudo sozinho: instala o `uv` (gerenciador do Python), baixa o projeto para `%LOCALAPPDATA%\OpenJarvis`, instala o **Ollama** (programa que roda a IA no seu PC) e baixa um modelo pequeno, o `qwen3.5:2b`. Ao final pergunta se quer iniciar o servidor junto com o Windows; pode responder como preferir.

> Esse endereço é do projeto original (open-jarvis). O seu fork usa o mesmo instalador.

## Passo 2: conferir se está tudo certo

Abra um PowerShell **novo** e rode:

```powershell
cd "$env:LOCALAPPDATA\OpenJarvis\src"
uv run jarvis doctor
```

O `doctor` mostra o que está funcionando e o que falta.

## Passo 3: conversar com o modelo local

```powershell
uv run jarvis ask "Olá! Quem é você?"
uv run jarvis chat
```

### Recomendação para o seu PC (8 GB de RAM, Intel i5-5200U, sem placa de vídeo dedicada)

Seu computador é antigo e roda a IA só pelo processador, então vai ser **lento, mas funciona** com modelos pequenos:

- **Use o `qwen3.5:2b`** (o que o instalador já baixa, ~1,5 GB). É a melhor escolha para o seu PC. Espere respostas de poucas palavras por segundo.
- Se achar lento demais, teste um ainda menor: `ollama pull qwen3.5:0.8b` e use com `-m qwen3.5:0.8b` (menos inteligente, mais rápido). Confira os nomes disponíveis em ollama.com/library.
- **Evite** modelos de 7B/9B ou maiores: com 8 GB de RAM (parte já usada pelo Windows) ficam lentíssimos ou travam o PC.
- Feche o navegador e outros programas pesados enquanto usa o Jarvis.
- A "placa de vídeo 128" é a gráfica integrada (128 MB), que não ajuda a IA. Não faz diferença instalar drivers para isso.
- Prefira o **terminal** (`jarvis chat`) ou o servidor (`jarvis serve`) ao aplicativo desktop, que é mais pesado e precisa instalar Rust e Visual Studio Build Tools (muitos GB). Para um PC como o seu, o desktop não vale o esforço agora.
- Seus 1 TB de armazenamento sobram.

Para trocar de modelo (só se tiver outra máquina mais forte no futuro):

```powershell
ollama pull qwen3.5:9b
uv run jarvis ask "Olá" -m qwen3.5:9b
```

## Passo 4: interface gráfica (duas opções)

**A. Aplicativo desktop (não recomendado para o seu PC):** baixe o instalador `.exe` na página de releases do projeto: https://github.com/open-jarvis/OpenJarvis/releases/latest. Ele precisa de Git, uv, Rust e Visual Studio Build Tools na primeira abertura, e vai guiar você na escolha do modelo.

**B. Pelo servidor local:**

```powershell
uv run jarvis serve
```

Confira abrindo http://127.0.0.1:8000/health no navegador. O servidor só aceita conexões do seu próprio computador (seguro por padrão).

## Passo 5: ativar a persona Jarvis

O arquivo `configs/openjarvis/prompts/personas/jarvis.md` é o texto que define o jeito do Jarvis (leal, educado, humor discreto). **Atenção:** ele foi escrito para o *resumo falado da manhã* (`jarvis digest`), e tem regras como "sem markdown, sem listas". Por isso há dois jeitos de usar:

**Resumo da manhã:** já usa a persona `jarvis` automaticamente, nada a fazer.

**Conversa normal (chat):** o chat lê a "alma" do assistente de um arquivo `SOUL.md` na pasta `%USERPROFILE%\.openjarvis`. Copie a persona para lá:

```powershell
$src = "$env:LOCALAPPDATA\OpenJarvis\src\configs\openjarvis\prompts\personas\jarvis.md"
New-Item -ItemType Directory -Force "$env:USERPROFILE\.openjarvis\personas\jarvis" | Out-Null
Copy-Item $src "$env:USERPROFILE\.openjarvis\personas\jarvis\SOUL.md"
```

Depois use sempre com `--persona jarvis`:

```powershell
uv run jarvis chat --persona jarvis
```

Para ele ser o padrão sem digitar a opção, copie para `%USERPROFILE%\.openjarvis\SOUL.md` em vez de `personas\jarvis\SOUL.md`. Para desligar: `--persona none`.

Dica: abra o `SOUL.md` no Bloco de Notas e troque "the user's preferred honorific" pelo jeito que quer ser chamado (por exemplo, "senhor Antônio"), e acrescente a linha "Responda sempre em português do Brasil".

## Atualizar ou desinstalar

```powershell
cd "$env:LOCALAPPDATA\OpenJarvis\src"
git pull --ff-only
uv sync --extra desktop --group desktop-native
```

Para remover: `Remove-Item -Recurse -Force "$env:LOCALAPPDATA\OpenJarvis"` (o Ollama e o uv ficam instalados).

## Problemas comuns

- **"jarvis não é reconhecido":** use `uv run jarvis ...` dentro da pasta `src`, como acima.
- **Erro com Python 3.14:** instale o 3.12.
- **Ollama não responde:** abra o app Ollama pelo menu Iniciar ou rode `ollama serve`.
- **Respostas lentas:** esperado no seu PC (sem placa de vídeo); fique no modelo pequeno e feche outros programas.
