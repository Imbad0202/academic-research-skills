# Academic Research Skills for Claude Code

[![Version](https://img.shields.io/badge/version-v3.24.7-blue)](https://github.com/Imbad0202/academic-research-skills/releases/tag/v3.24.7)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.20696614-blue)](https://doi.org/10.5281/zenodo.20696614)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC%20BY--NC%204.0-lightgrey)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Sponsor](https://img.shields.io/badge/sponsor-Buy%20Me%20a%20Coffee-orange?logo=buy-me-a-coffee)](https://buymeacoffee.com/crucify020v)

[English](README.md) | [简体中文版](README.zh-CN.md) | [繁體中文版](README.zh-TW.md) | [日本語版](README.ja-JP.md) | [한국어](README.ko-KR.md) | [Español](README.es-ES.md) | [Bahasa Indonesia](README.id-ID.md)

O ARS é um conjunto de cinco skills para o Claude Code que ajudam você a pesquisar, redigir, avaliar e revisar um artigo acadêmico.

> **A IA é seu copiloto, não o piloto.** Ela faz o trabalho braçal: localizar referências, formatar citações e conferir se os números e o argumento batem. Você define a pergunta, escolhe o método e decide o que vem depois de "eu argumento que".

- **Você decide.** O pipeline foi desenhado para parar em cada etapa e aguardar sua confirmação. Você escolhe a pergunta e o método, interpreta os resultados e responde por cada afirmação que submete.
- **Ele verifica o próprio trabalho.** Uma execução completa inclui duas verificações de integridade, uma antes da avaliação e outra antes da versão final, e as regras não permitem pular nenhuma delas. Se alguma não passar, você decide o que fazer, e sua decisão fica registrada.
- **Ele contesta seus argumentos.** Um Devil's Advocate ataca seu argumento e recebe a instrução de não ceder sem evidências. Depois que você revisa o texto, a reavaliação percorre cada apontamento dos revisores e verifica se a alteração descrita está de fato no manuscrito.
- **Ele diz o que não consegue verificar.** Leia [O que o ARS não pode informar](#o-que-o-ars-não-pode-informar) antes de confiar em um resultado.

O ARS não ajuda você a esconder o uso de IA. Ele pode aprender seu estilo de escrita a partir de amostras fornecidas por você, sinaliza trechos que soam artificiais e pode redigir uma declaração de uso de IA alinhada à política do periódico ou evento. [Por que o ARS funciona assim](docs/DESIGN_RATIONALE.md) (em inglês) apresenta a pesquisa por trás dessas escolhas.

## Instalação

Abra o Claude Code (CLI, VS Code ou JetBrains) e digite estes dois comandos:

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

Depois, execute `/ars-plan` e descreva o artigo em que você está trabalhando. O ARS inicia um diálogo guiado e ajuda você a mapear os capítulos.

Você precisa de uma versão recente do [Claude Code](https://docs.claude.com/en/docs/claude-code/setup), configurada e com login ativo. Isso basta para gerar arquivos em Markdown. O restante é opcional: Pandoc para arquivos do Word, um mecanismo LaTeX como o tectonic, além de fontes, para gerar PDFs, e Python para o modo de revisão, para triagem além do modo rápido, para algumas verificações automáticas (como consultar as referências recomendadas por um revisor), para alguns comandos extras e para a salvaguarda que limita em quais arquivos certos agentes podem gravar. [O guia de instalação](docs/SETUP.md) (em inglês) cobre tudo isso e as outras formas de instalação.

| Onde você trabalha | O que fazer |
|---|---|
| claude.ai ou Claude Desktop (planos pagos) | Adicione este repositório como um marketplace de plugins e instale `academic-research-skills` a partir dele ([passo a passo](docs/SETUP.md#install-from-claudeai-or-claude-desktop-account-marketplace)). No chat comum, as skills funcionam, mas as salvaguardas automáticas (hooks) e os agentes de plugin não rodam. |
| Codex CLI | Instale a [edição para Codex](https://github.com/Imbad0202/academic-research-skills-codex). |
| Pi | Instale o [wrapper para Pi](pi/README.md) mantido pela comunidade e leia primeiro suas limitações. |
| DeepSeek Harness e outras plataformas | Veja [THIRD_PARTY.md](THIRD_PARTY.md). O mantenedor não endossa esses ports nem audita seu código. O port para DeepSeek não inclui as salvaguardas automáticas. |
| O app independente do Claude Science | Ele foi encerrado, exceto para o plano Enterprise (8 de janeiro de 2027). O [Método 5](docs/SETUP.md#method-5-claude-science-import-v3140) explica como migrar skills importadas lá. O ARS não testou essa migração nem verificou se as skills rodam no Claude Science dentro do Claude. |

## O que está incluído

Você pode usar uma skill isoladamente ou executar o pipeline completo. Diga o que precisa em linguagem simples, e o ARS escolhe a skill e o modo, ou pergunta quando o pedido não estiver claro. Se a skill ou o modo errado for acionado, use um comando direto, como `/ars-reviewer` ou `/ars-revision`.

| Skill | O que faz | Experimente dizer |
|---|---|---|
| **Deep Research** v2.12.1 | Encontra e verifica fontes e ajuda a formular uma pergunta de pesquisa. 8 modos, incluindo revisão de literatura, revisão sistemática e checagem de fatos. | "Guie minha pesquisa sobre X" ou "Avalie esta fonte antes de citá-la" |
| **Academic Paper** v3.3.1 | Planeja, redige e revisa artigos, verifica citações e converte formatos. 11 modos. | "Me guie na escrita de um artigo" ou "Revise meu rascunho com base nestes pareceres" |
| **Academic Paper Reviewer** v1.11.1 | Simula revisão por pares (Journal-Fit Reviewer + 3 revisores dinâmicos + Devil's Advocate). 6 modos. | "Avalie este artigo" |
| **SR-Screener** v1.0.0 | Faz a triagem dos seus resultados de busca conforme seus critérios de elegibilidade. Na triagem completa, dois revisores de IA avaliam cada registro separadamente. Quando um decide incluir e o outro excluir um registro, um terceiro decide por padrão. O modo rápido usa um único revisor. 8 modos. | "Transforme minha proposta em um protocolo de triagem" |
| **Academic Pipeline** v3.24.7 | Executa todo o fluxo abaixo e pede sua confirmação em cada etapa. | "Quero escrever um artigo de pesquisa completo" |

```text
Pesquisa → Redação → Verificação de integridade → Avaliação → Revisão → Reavaliação → Nova revisão → Verificação final de integridade → Finalização → Resumo do processo
```

As etapas de revisão dependem da decisão da avaliação, e o resumo do processo é opcional.

O Academic Paper redige em chinês tradicional, em inglês ou nos dois idiomas, e escreve o resumo nos dois, a menos que você escolha apenas um. O modo socrático do Deep Research e o modo de planejamento do Academic Paper também aceitam outros idiomas. Se um pedido no seu idioma não acionar uma skill, use um comando ou cite o nome da skill. O ARS oferece suporte a APA 7 (padrão), Chicago, MLA, IEEE e Vancouver, e gera arquivos em Markdown, DOCX (via Pandoc quando disponível), LaTeX e PDF. [Como usar o ARS](docs/USAGE.md) (em inglês) mostra o que dizer em cada modo.

Uma execução completa para um artigo de 15.000 palavras custa cerca de US$ 2,80 a US$ 7 nos preços de tabela de dezembro de 2026, dependendo do modelo e antes dos descontos de cache. Seu custo pode ser maior. [Desempenho e custos](docs/PERFORMANCE.md) traz os detalhes e as configurações recomendadas.

O ARS nunca executa experimentos. Se o seu artigo precisar de um, faça uma pausa após a etapa de pesquisa, realize o experimento com o [Experiment Agent](https://github.com/Imbad0202/experiment-agent) complementar ou por conta própria e traga os resultados e registros de volta antes de redigir ([como fazer](docs/USAGE.md#companion-experiment-agent)). O ARS confronta suas afirmações com os resultados que você relata, não com o experimento em si.

## O que o ARS não pode informar

O ARS verifica o manuscrito e o processo que você relata: se as citações existem, se as fontes sustentam as afirmações e se métodos, resultados, figuras e tabelas relatados são coerentes entre si. Algumas verificações usam amostras ou o julgamento de uma IA. Uma auditoria mais abrangente, que avalia as afirmações em confronto com as fontes citadas (por padrão, por amostragem acima de 100 citações), vem desativada por padrão, e seu avaliador de IA não foi calibrado. Quando ativada, afirmações consideradas sem respaldo bloqueiam a geração dos arquivos finais. Para ativá-la, defina `ARS_CLAIM_AUDIT=1`, como mostra [o guia de instalação](docs/SETUP.md#optional-environment-flags-v351).

- **Ele não comprova que a pesquisa aconteceu.** O ARS **não** comprova que os procedimentos foram de fato executados, que os dados brutos são autênticos ou que os resultados são reprodutíveis. Uma fabricação relatada de forma consistente pode passar. Veja [os limites completos](POSITIONING.md#integrity-checks-and-the-empirical-work-boundary).
- **Suas avaliações podem estar erradas.** Um revisor de IA pode interpretar mal o seu manuscrito, ceder facilmente ou compartilhar os mesmos pontos cegos de quem escreveu. Em uma avaliação completa, o ARS verifica se existem as fontes sugeridas por dois dos revisores, e uma checagem por IA compara as fragilidades apontadas com o seu manuscrito. Ele não verifica se a fonte sugerida é adequada, e a precisão de ambas as checagens não foi medida. Confirme cada comentário antes de agir com base nele. As avaliações atuais em uso real permanecem como `NOT_CALIBRATED`. Não as interprete como previsão da decisão de um periódico.
- **Suas regras são instruções, não garantias.** A maioria delas são prompts que a IA segue, e o efeito de muitas ainda não foi medido.
- **As decisões de triagem são apenas apoio.** Sua equipe de revisão deve verificá-las antes de relatar os números.

O ARS roda no Claude e consulta citações em bases acadêmicas públicas. Verificações feitas por modelos de outra empresa são opcionais e só rodam depois que você as configura e concorda com o uso. [Fluxos de dados](docs/DATA_FLOWS.md) explica o que os scripts do próprio ARS enviam e armazenam, e como desativá-los. [O registro de riscos](docs/RISK_REGISTER.md) lista os riscos conhecidos, e [Disponibilidade de controles](docs/CONTROL_AVAILABILITY.md) mostra quais salvaguardas funcionam na sua instalação.

## Exemplo de resultado

[Veja os arquivos de uma execução real](examples/showcase/), incluindo o [artigo final](examples/showcase/full_paper_apa7.pdf), os pareceres de avaliação e os relatórios de integridade.

Essa execução é de março de 2026 e usou uma versão inicial, portanto não reflete o desempenho atual. Ela também evidencia os limites. Após três rodadas de verificações de integridade, [uma auditoria separada](examples/showcase/post_publication_audit_2026-03-09.pdf) ainda encontrou problemas em 21 das 68 referências finais. As verificações atuais não foram medidas neste artigo.

O artigo lista Claude (Anthropic) como autor porque quem conduzia a pesquisa pediu isso nesse experimento. Não se trata de uma publicação da Anthropic, e o ARS não reivindica autoria.

## Mais documentação

- **Como funciona:** [arquitetura](docs/ARCHITECTURE.md), [todos os modos](MODE_REGISTRY.md) e [escopo e posicionamento](POSITIONING.md) (documentos em inglês)
- **Leitura guiada:** [Academic Writing Shouldn't Be a Solo Act](https://open.substack.com/pub/edwardwu223235/p/academic-writing-shouldnt-be-a-solo?r=4dczl&utm_medium=ios) (em inglês), um guia passo a passo completo, também disponível [em chinês](https://open.substack.com/pub/edwardwu223235/p/ai?r=4dczl&utm_medium=ios)
- **O projeto:** [governança](GOVERNANCE.md), [segurança](SECURITY.md) e [como contribuir](CONTRIBUTING.md)

## Registro de alterações

As três versões mais recentes. O histórico completo está em [CHANGELOG.md](CHANGELOG.md).

### v3.24.7 (2026-12-22)

**Se você usa os recursos que dependem de Python, atualize o PyYAML manualmente.** Versões anteriores à 6.0.5 têm uma falha de segurança (CVE-2026-142207). Atualizar o ARS não atualiza o PyYAML, e os scripts não avisam se a versão estiver desatualizada. No terminal, execute `python3 -m pip install --upgrade "PyYAML>=6.0.5"`, que exige Python 3.10 ou superior. Esta versão também corrige a verificação de citações em vários estilos e conserta as importações do Zotero, do Obsidian e do Covidence. Algumas chaves de citação podem mudar ao importar novamente, portanto confira os rascunhos que as citam.

### v3.24.6 (2026-12-13)

Adiciona uma verificação opcional de retratações para uma lista de DOIs fornecida por você. A verificação envia esses DOIs para a OpenAlex e a Crossref. Durante uma avaliação, você vê a lista antes e decide se quer executá-la. No momento do lançamento, o recurso havia sido testado apenas com dados fictícios, não com consultas reais. O modelo recomendado do Google para verificações entre modelos agora é o Gemini 4 Neon, pois o Google descontinuou o Gemini 4 Argon. Essa escolha é provisória e se baseia em custo e velocidade, não em precisão medida. Se a sua configuração ainda indicar o Argon, o ARS faz a verificação com apenas um modelo.

### v3.24.5 (2026-11-26)

O modo `full` do Academic Paper volta a verificar citações quando suas próprias rodadas de revisão as alteram. Alterações pedidas diretamente no chat não entram nessa verificação. A primeira busca de fontes do Deep Research agora exige, por regra, o mesmo título, ressalvadas pequenas diferenças de formatação, e o mesmo sobrenome do primeiro autor. Você também pode pedir ao ARS que verifique até quatro premissas por trás de uma afirmação específica. Essa verificação não julga a afirmação em si, que continua passando por uma checagem cruzada separada, e pode deixar passar premissas de uma afirmação complexa. Leia cada resultado com atenção, pois o resumo pode indicar que todas as premissas necessárias se sustentam mesmo quando nenhuma tem respaldo.

## Colaboradores

Criado e mantido por **Cheng-I Wu** (吳政宜). O arquivo [CONTRIBUTORS.md](CONTRIBUTORS.md) dá crédito às pessoas que contribuíram com skills, traduções, correções e ideias.

## Licença

[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Você pode compartilhar e adaptar o ARS para fins não comerciais, desde que dê os devidos créditos:

```text
Based on Academic Research Skills by Cheng-I Wu
https://github.com/Imbad0202/academic-research-skills
```
