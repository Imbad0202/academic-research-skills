# Academic Research Skills for Claude Code

[![Version](https://img.shields.io/badge/version-v3.24.7-blue)](https://github.com/Imbad0202/academic-research-skills/releases/tag/v3.24.7)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.20696614-blue)](https://doi.org/10.5281/zenodo.20696614)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC%20BY--NC%204.0-lightgrey)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Sponsor](https://img.shields.io/badge/sponsor-Buy%20Me%20a%20Coffee-orange?logo=buy-me-a-coffee)](https://buymeacoffee.com/crucify020v)

[English](README.md) | [简体中文版](README.zh-CN.md) | [繁體中文版](README.zh-TW.md) | [日本語版](README.ja-JP.md) | [한국어](README.ko-KR.md) | [Português](README.pt-BR.md) | [Bahasa Indonesia](README.id-ID.md)

ARS es un conjunto de cinco skills para Claude Code que te ayudan a investigar, redactar, revisar y corregir un artículo académico.

> **La IA es tu copiloto, no el piloto.** Se encarga del trabajo pesado: buscar referencias, dar formato a las citas y comprobar que los datos y la argumentación concuerden. Tú defines la pregunta, eliges el método y decides qué va después de «Sostengo que».

- **Tú decides.** El flujo de trabajo está diseñado para detenerse en cada fase y esperar tu confirmación. Tú eliges la pregunta y el método, interpretas los resultados y respondes de cada afirmación que envías.
- **Comprueba su propio trabajo.** Una ejecución completa incluye dos verificaciones de integridad, una antes de la revisión y otra antes de la versión final, y las reglas no permiten saltarse ninguna de las dos. Si alguna no se supera, tú decides qué hacer y tu decisión queda registrada.
- **Cuestiona tus argumentos.** Un Devil's Advocate pone a prueba tu planteamiento con la instrucción de no ceder sin pruebas. Cuando terminas de corregir el borrador, la nueva revisión repasa cada objeción de los revisores y comprueba si el cambio que describes está realmente en el manuscrito.
- **Indica lo que no puede comprobar.** Consulta [Lo que ARS no puede decirte](#lo-que-ars-no-puede-decirte) antes de fiarte de un resultado.

ARS no sirve para ocultar que has usado IA. Puede aprender tu estilo de escritura a partir de textos que le facilites, señala pasajes que suenan generados por una máquina y redacta una declaración de uso de IA ajustada a la política de la revista o congreso. En [Por qué ARS funciona así](docs/DESIGN_RATIONALE.md) (en inglés) se recoge la investigación que respalda estas decisiones.

## Instalación

Abre Claude Code (CLI, VS Code o JetBrains) y escribe estos dos comandos:

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

Después, ejecuta `/ars-plan` y describe el artículo en el que estás trabajando. ARS iniciará un diálogo guiado para ayudarte a estructurar los capítulos.

Necesitas una versión reciente de [Claude Code](https://docs.claude.com/en/docs/claude-code/setup), configurada y con la sesión iniciada. Con eso basta para generar archivos en Markdown. El resto es opcional: Pandoc para documentos de Word, un motor de LaTeX como tectonic (junto con fuentes) para PDF, y Python para el modo de corrección, el cribado más allá del modo rápido, algunas comprobaciones automáticas (como buscar las referencias que recomienda un revisor), unos cuantos comandos adicionales y la salvaguarda que limita en qué archivos pueden escribir algunos agentes. En [la guía de instalación](docs/SETUP.md) (en inglés) se explica todo esto, así como el resto de métodos de instalación.

| Entorno de trabajo | Qué hacer |
|---|---|
| claude.ai o Claude Desktop (planes de pago) | Añade este repositorio como marketplace de plugins e instala `academic-research-skills` desde ahí ([pasos](docs/SETUP.md#install-from-claudeai-or-claude-desktop-account-marketplace)). En el chat normal las skills funcionan, pero no se ejecutan las salvaguardas automáticas (hooks) ni los agentes del plugin. |
| Codex CLI | Instala la [edición para Codex](https://github.com/Imbad0202/academic-research-skills-codex). |
| Pi | Instala el [adaptador para Pi](pi/README.md) mantenido por la comunidad y lee antes sus limitaciones. |
| DeepSeek Harness y otras plataformas | Consulta [THIRD_PARTY.md](THIRD_PARTY.md). El responsable del proyecto no avala estas adaptaciones ni audita su código. La adaptación para DeepSeek no incluye las salvaguardas automáticas. |
| La app independiente de Claude Science | Ya ha cerrado, salvo para Enterprise (8 de enero de 2027). El [método 5](docs/SETUP.md#method-5-claude-science-import-v3140) explica cómo trasladar las skills importadas allí. ARS no ha probado ese traslado ni si las skills funcionan en Claude Science dentro de Claude. |

## Qué incluye

Puedes usar una skill por separado o ejecutar todo el pipeline. Explica lo que necesitas con tus propias palabras y ARS elegirá la skill y el modo adecuados, o te preguntará si la petición no queda clara. Si arranca la que no corresponde, utiliza un comando directamente, como `/ars-reviewer` o `/ars-revision`.

| Skill | Qué hace | Prueba a decir |
|---|---|---|
| **Deep Research** v2.12.1 | Busca y verifica fuentes y te ayuda a perfilar la pregunta de investigación. 8 modos, incluidos revisión bibliográfica, revisión sistemática y verificación de hechos. | "Guía mi investigación sobre X" o "Evalúa esta fuente antes de citarla" |
| **Academic Paper** v3.3.1 | Planifica, redacta y corrige un artículo, comprueba citas y convierte formatos. 11 modos. | "Guíame en la redacción de un artículo" o "Corrige mi borrador con estos comentarios de los revisores" |
| **Academic Paper Reviewer** v1.11.1 | Simula la revisión por pares (Journal-Fit Reviewer + 3 revisores dinámicos + Devil's Advocate). 6 modos. | "Revisa este artículo" |
| **SR-Screener** v1.0.0 | Criba los resultados de búsqueda según tus criterios de elegibilidad. En un cribado completo, dos revisores de IA evalúan cada registro por separado. Cuando uno lo incluiría y el otro lo excluiría, por defecto decide un tercero. El modo rápido usa un solo revisor. 8 modos. | "Convierte mi propuesta en un protocolo de cribado" |
| **Academic Pipeline** v3.24.7 | Ejecuta el recorrido completo que figura a continuación y solicita tu confirmación en cada fase. | "Quiero escribir un artículo de investigación completo" |

```text
Investigación → Redacción → Verificación de integridad → Revisión → Corrección → Nueva revisión → Nueva corrección → Verificación final de integridad → Finalización → Resumen del proceso
```

Las fases de corrección dependen del dictamen de la revisión, y el resumen del proceso es opcional.

Academic Paper redacta en chino tradicional, inglés o ambos idiomas, y escribe el resumen en los dos salvo que elijas uno solo. El modo socrático de Deep Research y el modo de planificación de Academic Paper aceptan también otros idiomas. Si una petición en tu idioma no activa ninguna skill, usa un comando o indica el nombre de la skill. ARS admite los estilos APA 7 (por defecto), Chicago, MLA, IEEE y Vancouver, y genera salidas en Markdown, DOCX (mediante Pandoc cuando está disponible), LaTeX y PDF. En [Uso de ARS](docs/USAGE.md) (en inglés) puedes ver qué escribir para cada modo.

Una ejecución completa para un artículo de 15 000 palabras cuesta entre 2,80 y 7 dólares estadounidenses aproximadamente según las tarifas oficiales de diciembre de 2026, dependiendo del modelo y antes de los descuentos por caché. El coste real puede ser mayor. En [Rendimiento y coste](docs/PERFORMANCE.md) encontrarás los detalles y la configuración recomendada.

ARS nunca ejecuta experimentos. Si tu artículo necesita uno, detente tras la fase de investigación, realízalo con la herramienta complementaria [Experiment Agent](https://github.com/Imbad0202/experiment-agent) o por tu cuenta, y trae de vuelta los resultados y registros antes de empezar a redactar ([cómo hacerlo](docs/USAGE.md#companion-experiment-agent)). ARS contrasta tus afirmaciones con los resultados que declaras, no con el experimento en sí.

## Lo que ARS no puede decirte

ARS revisa el manuscrito y el proceso que declaras: comprueba si las citas existen, si las fuentes respaldan las afirmaciones y si los métodos, resultados, figuras y tablas descritos concuerdan entre sí. Algunas comprobaciones recurren a muestras o al criterio de una IA. Hay una auditoría más completa que contrasta las afirmaciones con las fuentes citadas (por defecto, sobre una muestra si se superan las 100 citas), pero está desactivada por defecto y su evaluador de IA no ha sido calibrado. Cuando se activa, las afirmaciones que considera sin respaldo bloquean la generación de los archivos finales. Para activarla, define `ARS_CLAIM_AUDIT=1` tal como indica [la guía de instalación](docs/SETUP.md#optional-environment-flags-v351).

- **No demuestra que la investigación se haya llevado a cabo.** ARS **no** acredita que los procedimientos se realizaran realmente, que los datos brutos sean auténticos ni que los resultados sean reproducibles. Una invención narrada de forma coherente puede superar los controles. Consulta [el alcance completo de este límite](POSITIONING.md#integrity-checks-and-the-empirical-work-boundary).
- **Sus revisiones pueden equivocarse.** Un revisor de IA puede interpretar mal tu manuscrito, ceder con facilidad o compartir los mismos puntos ciegos que quien redactó el texto. En una revisión completa, ARS busca si existen las fuentes que proponen dos de los revisores, y una comprobación con IA coteja las debilidades señaladas con tu manuscrito. No comprueba si una fuente sugerida encaja en el texto, y la precisión de ambas comprobaciones no está medida. Contrasta siempre cada comentario antes de aplicarlo. Las revisiones actuales en producción siguen marcadas como `NOT_CALIBRATED`. No las interpretes como una predicción del dictamen de una revista.
- **Sus reglas son instrucciones, no garantías.** La mayoría son indicaciones (prompts) que la IA sigue, y el efecto de muchas de ellas no se ha medido.
- **Las decisiones de cribado son solo una ayuda.** Tu equipo revisor debe verificarlas antes de informar de las cifras.

ARS funciona sobre Claude y consulta las citas en bases de datos académicas públicas. Las comprobaciones con el modelo de otra empresa son opcionales y solo se ejecutan cuando las configuras y las autorizas. En [Flujos de datos](docs/DATA_FLOWS.md) se detalla qué envían y almacenan los propios scripts de ARS y cómo desactivarlos. El [registro de riesgos](docs/RISK_REGISTER.md) enumera los riesgos conocidos, y [Disponibilidad de controles](docs/CONTROL_AVAILABILITY.md) muestra qué salvaguardas funcionan en tu instalación.

## Ejemplo de resultados

Puedes [ver los archivos de una ejecución real](examples/showcase/), incluidos el [artículo final](examples/showcase/full_paper_apa7.pdf), los informes de revisión y los informes de integridad.

Esta ejecución es de marzo de 2026 y se realizó con una versión temprana, por lo que no refleja el rendimiento actual. También ilustra los límites del sistema. Tras tres rondas de verificaciones de integridad, [una auditoría aparte](examples/showcase/post_publication_audit_2026-03-09.pdf) siguió encontrando problemas en 21 de las 68 referencias finales. Las comprobaciones actuales no se han medido con este artículo.

En el artículo figura Claude (Anthropic) como autor porque así lo pidió quien dirigía la investigación en ese experimento. No es una publicación de Anthropic, y ARS no reivindica autoría alguna.

## Más documentación

- **Cómo funciona:** [arquitectura](docs/ARCHITECTURE.md), [todos los modos](MODE_REGISTRY.md) y [alcance y posicionamiento](POSITIONING.md) (en inglés)
- **Lectura guiada:** [Academic Writing Shouldn't Be a Solo Act](https://open.substack.com/pub/edwardwu223235/p/academic-writing-shouldnt-be-a-solo?r=4dczl&utm_medium=ios), un recorrido completo en inglés, también disponible [en chino](https://open.substack.com/pub/edwardwu223235/p/ai?r=4dczl&utm_medium=ios)
- **El proyecto:** [gobernanza](GOVERNANCE.md), [seguridad](SECURITY.md) y [cómo contribuir](CONTRIBUTING.md)

## Registro de cambios

Las tres versiones más recientes. El historial completo está en [CHANGELOG.md](CHANGELOG.md) (en inglés). Los resúmenes en español de versiones anteriores (hasta v3.21.2) se conservan en el [archivo histórico](docs/changelog-archive/es-ES.md).

### v3.24.7 (2026-12-22)

**Si utilizas las funciones que requieren Python, actualiza PyYAML por tu cuenta.** Las versiones anteriores a la 6.0.5 tienen un fallo de seguridad (CVE-2026-142207). Actualizar ARS no actualiza PyYAML, y los scripts no avisan si tienes una versión antigua. En el terminal, ejecuta `python3 -m pip install --upgrade "PyYAML>=6.0.5"`, que requiere Python 3.10 o superior. Esta versión también corrige las comprobaciones de citas en varios estilos y repara las importaciones de Zotero, Obsidian y Covidence. Algunas claves de cita pueden cambiar al volver a importar, así que revisa los borradores que las citen.

### v3.24.6 (2026-12-13)

Añade una comprobación opcional de retractaciones para una lista de DOI que tú aportes. La comprobación envía esos DOI a OpenAlex y Crossref. Durante una revisión, verás primero la lista y decidirás si quieres ejecutarla. En el momento del lanzamiento solo se había probado con datos ficticios, no con consultas reales. El modelo de Google recomendado para las comprobaciones entre modelos pasa a ser Gemini 4 Neon, ya que Google ha retirado Gemini 4 Argon. Esta elección es provisional y se basa en el coste y la velocidad, no en una precisión medida. Si tu configuración sigue indicando Argon, ARS realizará la comprobación con un solo modelo.

### v3.24.5 (2026-11-26)

El modo `full` de Academic Paper vuelve a comprobar las citas cuando sus propias rondas de corrección las modifican. Los cambios que pidas directamente en el chat no quedan cubiertos. La primera búsqueda de fuentes de Deep Research exige ahora, por regla, el mismo título salvo pequeñas diferencias de formato y el mismo apellido del primer autor. También puedes pedir a ARS que verifique hasta cuatro premisas en las que se apoya una afirmación concreta. Esta verificación de premisas no evalúa la afirmación en sí, que sigue pasando por una comprobación cruzada independiente, y puede pasar por alto premisas de una afirmación compleja. Lee cada resultado, porque el resumen puede indicar que se cumplen todas las premisas necesarias cuando ninguna cuenta con respaldo.

## Colaboradores

Creado y mantenido por **Cheng-I Wu** (吳政宜). En [CONTRIBUTORS.md](CONTRIBUTORS.md) figuran las personas que han aportado skills, traducciones, correcciones e ideas.

## Licencia

[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Puedes compartir y adaptar ARS para uso no comercial siempre que reconozcas la autoría:

```text
Based on Academic Research Skills by Cheng-I Wu
https://github.com/Imbad0202/academic-research-skills
```
