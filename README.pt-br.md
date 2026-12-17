# SpecOps CLI

[![CI](https://github.com/paulo2nd/specops/actions/workflows/ci.yml/badge.svg)](https://github.com/paulo2nd/specops/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/speckit-specops.svg)](https://pypi.org/project/speckit-specops/)
[![Python](https://img.shields.io/pypi/pyversions/speckit-specops.svg)](https://pypi.org/project/speckit-specops/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Leia em: [English](README.md) | **Português (BR)**

**O SpecOps transforma o fluxo spec-driven do
[GitHub Spec Kit](https://github.com/github/spec-kit) em um processo imposto e
auditável.** Ele adiciona uma metodologia de *desenvolvimento atômico* guiada
por agentes sobre qualquer repositório Speckit — um ledger físico de estado,
evidências tipadas com coleta por máquina e revisão otimizada em tokens — **sem
substituir nem forkar um único arquivo do Speckit.**

> O Speckit dá aos seus agentes ótimos artefatos (spec → plan → tasks →
> implement). O SpecOps garante que eles realmente os sigam: o estado fica em
> disco e é verificável pelo Git, as evidências são coletadas por ferramentas em
> vez de alegadas pelo agente, e a revisão rejeita o mais cedo (e barato)
> possível.

## Por que SpecOps?

O desenvolvimento spec-driven com agentes de IA tem três modos de falha
recorrentes. O SpecOps trata cada um deles:

| Problema | Sem SpecOps | Com SpecOps |
|---|---|---|
| **Agentes alucinam progresso** | "Feito ✅" sem nenhuma prova | Toda tarefa fecha com evidência tipada; `--auto` anexa hashes de commit e diffs na fronteira do commit, e o gate de review verifica os testes |
| **O estado vive no chat** | Perdido a cada reset de contexto; não auditável | O estado é um ledger físico `status.yaml`, verificável pelo Git e seguro para recuperação |
| **Reviews são lentos e caros** | O agente lê o repositório inteiro | O `/speckit.specops.review` rejeita do mais barato para o mais caro (reconcile → perfis de gate (lint/test por padrão) → working tree/diff efetivo → drift) antes de ler qualquer código |

## O que ele adiciona ao Speckit

- **📒 Ledger físico de estado (Repo-as-State).** Um `status.yaml` versionado e
  estruturado rastreia fase, tarefas, evidências e ciclos de review. Mutado
  apenas por comandos `specops` — nunca editado à mão, nunca mantido na memória
  do agente. As mudanças de estado são atômicas e seguras contra interrupção,
  protegidas por concorrência otimista (um `revision` monotônico) e por uma
  checagem de identidade do workspace (feature / branch / baseline); ledgers
  antigos migram sem perdas, com backup.
- **🔬 Coleta automatizada de evidências.** `complete-task --auto` colhe commits
  e diffs e os registra como evidência tipada — mecanicamente, nunca narrado pelo
  agente. A verificação de testes acontece uma vez no gate de review
  (`specops preflight`), não por tarefa, mantendo o loop de implementação barato.
  Uma tarefa não pode ficar `DONE`, e nenhuma mudança é aprovada, sem prova.
- **🔁 Uma máquina de estados de fases ligada ao ciclo de vida.** O SpecOps é uma
  extensão do Spec Kit: hooks invocam os comandos dele antes ou depois de cada
  estágio, de modo que o ledger é criado e as fases avançam automaticamente — o
  humano nunca faz a escrituração à mão.
- **✂️ Review cirúrgico otimizado em tokens.** O comando `/speckit.specops.review`
  instalado revisa apenas os arquivos do diff efetivo e para na primeira
  rejeição barata.
- **📐 Verificação empírica e gates.** `specops consistency` e
  `specops reconcile` são gates por código de saída que você pode plugar no CI
  ou nos prompts dos agentes.
- **➕ Aditivo e reversível.** O SpecOps é instalado e removido pelo próprio
  sistema de extensões do Spec Kit. Ele não altera nenhum prompt, template ou
  script do Spec Kit.

## Requisitos

| | Necessário |
|---|---|
| Python | 3.10 ou mais novo |
| Git | 2.30 ou mais novo |
| **Spec Kit** | **0.15.1 (julho de 2026) ou mais novo, com o comando `specify` instalado** (`uv tool install specify-cli`). Testado na 0.15.1 e na versão mais recente. Criar um projeto com `uvx` não deixa o comando instalado. |

O Spec Kit e o SpecOps têm numerações de versão separadas. Os dois terem uma 0.15.1 é
coincidência. Instalar o SpecOps não instala o Spec Kit, nem pelo pip nem pelo conda. Não
instale o Spec Kit pelo conda-forge: o `specify-cli` 1.0.0 de lá é uma versão antiga, sem os
comandos `extension`.

**Usa um Spec Kit mais antigo?** Atualize-o (recomendado):

```bash
uv tool install --force specify-cli
```

ou use o último SpecOps compatível com ele:

```bash
pip install "speckit-specops<0.15"
```

Volte para o 0.14.x apenas em projetos que ainda não estão no pacote de extensão: o 0.14.x
não o entende. Os comandos de ledger e de gate nunca precisam do `specify`; só o
`specops init` e os `specops extension …` precisam.

## Instalação

Instale o comando `specops` pelo PyPI ou pelo conda-forge:

```bash
pip install speckit-specops                        # ou pipx / uv tool install speckit-specops
conda install -c conda-forge speckit-specops       # ou mamba install
```

Nenhum I/O de rede após a instalação. Uma versão nova chega ao conda-forge algumas horas
depois do PyPI, quando o build dela é aceito.

A extensão do Spec Kit vem **dentro** do comando `specops`, então você não a baixa à parte:
o `specops init` (abaixo) a instala no projeto com o próprio `specify extension add` do
Spec Kit.

O SpecOps está no catálogo da comunidade do Spec Kit, então o `specify extension search specops`
o encontra. Esse catálogo serve só para descoberta: o Spec Kit recusa o
`specify extension add specops` sem uma URL. Instale com `specops init`.

<details>
<summary>Instalando a extensão direto do arquivo da release</summary>

Cada release no GitHub também traz a extensão como `specops-extension-<versão>.zip`, o
mesmo arquivo que o catálogo aponta. Dá para instalá-lo direto pelo Spec Kit:

```bash
specify extension add specops --from https://github.com/paulo2nd/specops/releases/download/v0.15.1/specops-extension-0.15.1.zip
specops init          # continua necessário: instala os workflows e conclui a configuração
```

O comando `specops` precisa estar instalado mesmo assim, porque todos os hooks o chamam. O
Spec Kit pede confirmação porque você está instalando a partir de uma URL.

Para passar a um arquivo mais novo, atualize o comando `specops`, rode o mesmo comando com a
URL nova e `--force`, e depois rode `specops init` de novo: o `--force` deixa os comandos do
SpecOps só na integração ativa do Spec Kit, e o `specops init` devolve os das outras. É mais
simples usar o `specops extension update`, que não precisa de URL e cobre todas as integrações.

O `specify extension update` não atualiza o SpecOps, porque o catálogo da comunidade serve só
para descoberta. Ele pula o SpecOps e mesmo assim termina com "All extensions are up to date!",
o que não diz nada sobre o SpecOps.

</details>

## Início rápido

```bash
# Em um projeto criado com `specify init`:
specops init          # confere os requisitos e instala a extensão do SpecOps
```

É só isso. A partir daqui você conduz o Speckit como sempre
(`/speckit.specify`, `/speckit.plan`, `/speckit.tasks`, `/speckit.implement`) e
o agente cuida do ledger e das transições de fase sozinho. Em scripts, use
`specops extension install`: o resultado é o mesmo e ele nunca faz perguntas. Consulte o
estado a qualquer momento:

```bash
specops status show
```

### Atualizando

Atualize o comando e depois a extensão em cada projeto:

```bash
pip install --upgrade speckit-specops          # ou: conda update -c conda-forge speckit-specops
specops extension update                       # em cada projeto
```

O `specops extension update` aplica a extensão que veio com a versão recém-instalada, sem
rede. Ele não usa o catálogo do Spec Kit, e o `specify extension update` não é necessário.

### Atualizando do 0.14.x ou anterior

```bash
pip install --upgrade speckit-specops
specops extension migrate
```

Isso troca a instalação antiga pelo pacote de extensão e mantém o `specops.json`,
todos os ledgers e as suas outras extensões. Se algo falhar, o projeto volta a ser
como era. Enquanto você não migra, a instalação antiga continua funcionando. O
comando de review era `/specops-review` e agora é `/speckit.specops.review`.

## Como funciona

O SpecOps tem duas partes: a ferramenta de linha de comando `specops`, que faz o trabalho,
e uma extensão do Spec Kit, que diz ao seu agente quando usá-la. O `specops init` instala a
extensão que vem dentro da ferramenta. Você continua digitando os comandos do Spec Kit: em
cada estágio, um hook faz o agente ler e seguir as regras do SpecOps. Você nunca chama nada a
mais. (O `speckit.specops.step`, que pode aparecer no menu do agente, é interno.)

| Estágio Speckit | O que o SpecOps faz |
|---|---|
| **specify** | Marca o repositório como gerenciado pelo SpecOps (informativo; ainda sem ledger) |
| **clarify / checklist / analyze** | Registra a decisão de rodar; um skip é derivado — nunca forçado — no estágio seguinte (`record-step`, com buffer antes de o ledger existir) |
| **plan** | Impõe a verificação empírica de caminhos e o gate `consistency` |
| **tasks** | Cria o ledger (`status init-spec`, drenando decisões em buffer), avança a fase para `TASKS` e exige tags de cobertura `[SC-xxx]` em toda tarefa |
| **implement** | Abre `IMPLEMENT`, resolve o read set mínimo do mapa de contexto e parte dele para as leituras (orientação, nunca um gate nem um teto para discovery; no-op sem mapa), executa o loop do ledger com evidências e então abre `REVIEW` |
| **converge** | Falha fechado *antes* de uma mutação irregistrável da lista de tarefas (`sync-tasks --check`), depois registra as tarefas anexadas com tags de cobertura (`sync-tasks`) |
| **taskstoissues** | Nada — verificado como somente leitura para o estado do ledger, protegido por teste de regressão |
| **review** | O `/speckit.specops.review` valida o diff e registra `APPROVED` / `REJECTED` |

A máquina de fases é `SPECIFY → PLAN → TASKS → IMPLEMENT → REVIEW → DONE`.
Se o SpecOps não estiver configurado em um projeto, os prompts do Speckit continuam
funcionando sozinhos — as regras do SpecOps são ignoradas, e o agente diz como concluir a
configuração.

## Comandos em resumo

| Comando | O que faz |
|---|---|
| `specops init` | Configura o SpecOps em um projeto Spec Kit: confere os requisitos, oferece `git init`, instala a extensão |
| `specops extension …` | `install`, `update`, `migrate`, `disable`, `enable`, `remove`, `status` da extensão e dos seus workflows `specops` e `specops-lite` |
| `specops status …` | Conduz o ledger: `show`, `init-spec`, `start-task`, `complete-task`, `amend-task`, `transition-phase`, `record-step`, `sync-tasks`, `migrate`, `rebaseline` |
| `specops feature …` | Operações de recuperação sobre a própria feature: `use` (reaponta a feature ativa), `rename` (renumera sem perder o ledger) |
| `specops preflight` | Gate determinístico de review, do mais barato para o mais caro — seguro para CI (antigo `specops review`) |
| `specops reconcile` | Gate somente leitura: todo commit registrado é alcançável, toda tarefa `DONE` tem evidência |
| `specops consistency` | Gate somente leitura: tags de cobertura SC + sufixos de ação nos caminhos do plano |
| `specops doctor` | Diagnóstico de saúde somente leitura sobre todas as superfícies do SpecOps |
| `specops report` | Superfície de máquina compacta e estável para o status da feature ativa |
| `specops context …` | Mapa de contexto: ownership, read sets por fase, impacto, staleness |
| `specops trace …` | Rastreabilidade ponta a ponta; classifica e reconhece drift do diff efetivo |
| `specops gate …` | Suíte de gate-profiles e inspeção de evidências estruturadas |
| `specops handoff …` | Handoffs corretivos estruturados; registra o escopo revisado de cada round; importa findings externos (JSON/SARIF) |
| `specops lane …` | Lane leve para mudanças pequenas e reversíveis |

A referência completa — flags, códigos de saída, contratos JSON, exemplos e o
fluxo de review — está em **[docs/commands.md](docs/commands.md)** (em inglês).

### Estabilidade e contract freeze

Construindo automação sobre o SpecOps? **[docs/stability.md](docs/stability.md)**
é o *contract freeze* para a 1.0: ele classifica cada superfície voltada ao
adotante — `specops.json`, `status.yaml`, `lane.yaml`, arquivos de gate-profile,
o envelope de saída `--json`, códigos de saída, o contrato de entrada de
findings, o arquivo de context-map e a saída SARIF — como **congelada**, e
enuncia a regra aditivo-vs-quebra e as obrigações de versionamento/migração
pós-1.0 de cada uma. Toda saída `--json` carrega um `output_version` para que
você detecte mudanças de envelope.

### Operações de recuperação

Dois estados que uma sessão interrompida deixa para trás não tinham nenhum movimento
legal, então o único caminho adiante era editar à mão justamente os arquivos que o
ledger existe para tornar confiáveis. Ambos agora são comandos que **registram** a
correção em vez de escondê-la:

- **Uma tarefa fechada com evidência errada.** `specops status amend-task <id>
  --evidence … --reason …` anexa a correção: ela passa a ser a evidência atual da
  tarefa, o registro anterior é preservado como histórico substituído, e a tarefa
  *não* é reaberta. Uma tarefa emendada é mais informativa do que uma silenciosamente
  correta — é isso que impede a emenda de virar um jeito de lavar um fechamento ruim.
- **O ponteiro da feature ativa.** `specops feature use <dir>` reaponta
  explicitamente (e o `status init-spec` registra a feature que inicializou),
  enquanto `specops feature rename <antigo> <novo>` leva uma renumeração pelo
  diretório, identidade do ledger, referência de branch e ponteiro com todo fato
  registrado intacto.

O SpecOps resolve a feature ativa com a mesma precedência que o Spec Kit usa —
`SPECIFY_FEATURE_DIRECTORY` antes de `.specify/feature.json` — para que as duas
ferramentas nunca respondam sobre features diferentes a partir do mesmo estado do
repositório.

## Como o SpecOps se comporta: um caminho pavimentado que você pode deixar — mas fica registrado

O SpecOps não é nem um gate rígido que te bloqueia nem uma sugestão que você
pode ignorar. Ele apresenta um **caminho correto** e permite **desviar — desde
que o desvio seja registrado**. O que ele bloqueia é o desvio *silencioso*, não
o desvio em si:

- Um caminho que você mudou e o plano não previu não é rejeitado — você o
  **reconhece** com um motivo (`specops trace acknowledge`).
- Um finding de review que se revela falso positivo não é um beco sem saída —
  você o **descarta** com um motivo (`specops handoff finding dismiss`).
- Um gate que foi pulado é **registrado** como finding, nunca aprovado em
  silêncio.

O SpecOps **registra** o desvio e seu motivo; ele **não** julga se o motivo é
bom — essa decisão é do time, não da ferramenta. (Um pequeno núcleo de gates
críticos de segurança — mudanças em schemas persistidos, segredos, quebras de
contrato público, ações destrutivas — *não* é perfurável; ali o SpecOps para e
pergunta a um humano.)

## Configuração — `specops.json`

| Chave | Propósito | Padrão |
|---|---|---|
| `test_command` | Comando executado pelo gate de review (`specops preflight`) | `pytest` |
| `lint_command` | Gate de lint executado por `specops preflight` (vazio = pulado) | `""` |
| `skills_dir` | Diretório de onde o prompt de review carrega skills | `.specify/skills` |
| `review_round_cap` | Máximo de rounds de review semântico antes de o SpecOps parar e pedir a um humano | `10` |
| `native_review` | Opcional, por integração: `{"<integração>": {"command": "…" \| null, "effort": "…"}}` — sobrescreve o revisor de código nativo que o `/speckit.specops.review` invoca. Aplicado no `specops extension update` | *(ausente — mapa embutido)* |

Chaves desconhecidas são preservadas em um novo `init`.

### Revisão de código nativa

O `/speckit.specops.review` invoca o **revisor de código nativo** do agente quando a integração
tem um que o próprio agente consegue rodar sobre o diff do round — hoje o `/code-review`
do Claude Code, pela ferramenta Skill, com esforço `high`. O comando de review diz em qual
integração está rodando e o que ela deve fazer: rodar o seu revisor nativo ou revisar
manualmente quando não há um. Quando o revisor nativo não roda, o revisor registra um finding advisory `native-review-not-run` em vez de cair em
silêncio para a revisão manual, e o próximo round corretivo roda o revisor também sobre
o range daquele round. Use `native_review` no `specops.json` para mudar o esforço,
indicar um revisor próprio do projeto ou desligá-lo para uma integração.

> **Rode o `/speckit.specops.review` na sessão principal.** O revisor nativo só é confiável
> ali. Um subagente delegado pode não ter a ferramenta Skill e, mesmo tendo, o
> `/code-review` roda em segundo plano e reporta depois que o subagente já retornou,
> então os findings não chegam ao veredito. Um subagente registra
> `native-review-not-run` em vez de invocá-lo. O revisor nativo complementa a revisão
> do próprio agente e não a substitui: segue a sua própria receita e pode pular testes
> e Markdown (spec, plan, tasks).

### Integridade dos rounds de review

Cada round de review registra o escopo de código que cobriu — um round **âncora** o
`baseline..HEAD` completo, um round **corretivo** apenas o delta desde o último review —
derivado do git, nunca escolhido à mão (`specops handoff record-scope`). A aprovação
falha fechada a menos que os escopos registrados, juntos, cubram a feature inteira, então
nenhum `APPROVED` se apoia em um hunt parcial. Se o review continuar ciclando além de
`review_round_cap`, o SpecOps para e pede a um humano em vez de rodar sem limite (suba o
cap, aprove, ou refaça o baseline para retomar). Ledgers anteriores a esse comportamento
degradam para o caminho de aprovação anterior.

**Rounds acumulam cobertura; não a estreitam.** O delta de um round corretivo é onde os
defeitos têm mais chance de estar, mas é uma *prioridade*, não uma fronteira: o
`record-scope` também imprime o conjunto `baseline..HEAD` completo, com o restante
marcado como **ainda não re-verificado neste round**, de modo que um defeito que um
round anterior deixou passar não pode ser escondido dos rounds seguintes pela
ferramenta. Se seu orçamento de contexto não alcançar o conjunto inteiro, essa é uma
decisão legítima — a diretiva pede que você a registre, em vez de deixar a ferramenta
tomá-la silenciosamente. O comando também nomeia qualquer caminho de produto que
**nenhum** round registrado jamais alcançou, e a aprovação falha fechada enquanto esse
conjunto não estiver vazio. A cobertura é derivada apenas de ranges de commit, então um
round só recebe crédito pelo que ainda pode ser verificado: se um rebase ou squash
órfãou um HEAD de review registrado, um único `specops handoff record-scope` no round
aberto re-ancora sobre `baseline..HEAD` — uma reescrita custa um re-escopo, nunca um
re-review.

## Política de idiomas

Toda a saída operacional do SpecOps (mensagens do CLI, comandos do agente) é em
inglês. Sua prosa (`spec.md`, `plan.md`, descrições de tarefas) pode estar em
**qualquer idioma** — o SpecOps analisa apenas tokens estruturais (`SC-\d+`,
`T\d+`, sufixos de ação), nunca o conteúdo.

## Integrações suportadas

O SpecOps é instalado pelo próprio Spec Kit, então funciona nas integrações em que o Spec Kit
consegue adicionar comandos de extensão, no formato que cada uma usa (skills, Markdown ou
TOML). Integrações sem arquivos de comando, como a `none`, são puladas.

Os testes automáticos o instalam no Claude Code, no Gemini, no Codex e no GitHub Copilot. O
ciclo completo com um agente de verdade só foi testado no Claude Code. Encontrou um problema em
outra? [Abra uma issue](https://github.com/paulo2nd/specops/issues).

## Desinstalação

Em cada projeto:

```bash
specops extension remove            # mantém o specops.json e os ledgers
specops extension remove --purge    # também os apaga: o histórico de execução se perde
```

Isso remove os comandos, hooks e workflows do SpecOps de todas as integrações. Depois, remova a
ferramenta com `pip uninstall speckit-specops` (ou `conda remove speckit-specops`).

Um projeto configurado pelo 0.14.x ou anterior precisa rodar `specops extension migrate` antes.

## Contribuindo

Contribuições são bem-vindas — veja o [CONTRIBUTING.md](CONTRIBUTING.md) para o
setup de desenvolvimento, os gates de qualidade e os princípios do projeto. O
SpecOps está em `0.x`; a superfície do CLI e o formato do ledger ainda podem
mudar antes da `1.0` (veja o [CHANGELOG.md](CHANGELOG.md)).

## Licença

[MIT](LICENSE) © Paulo Segundo
