# Quick Start

Get from zero to your first AI-assisted research in 3 steps.

## Step 1: Open Claude Code

If you do not have [Claude Code](https://docs.claude.com/en/docs/claude-code/setup) yet, install it:

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Go to your project folder and start it:

```bash
cd /path/to/your/project
claude
```

## Step 2: Install ARS

Type these two commands inside Claude Code:

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

[The setup guide](docs/SETUP.md) covers the other ways to install (copied skill folders, claude.ai, Cowork) and the optional tools for Word and PDF output.

## Step 3: Start researching

Tell Claude what you want to do. ARS picks the skill and mode, or asks you when the request is unclear.

### Example: Guided research (Socratic mode)

```
You: "I have a vague idea about AI's impact on higher education quality assurance,
      but I'm not sure how to frame the research question. Can you guide me?"
```

Claude will enter Socratic mode — asking questions to help you clarify your thinking, not giving you answers directly. The dialogue often takes 5-15 rounds and works toward a focused research question and a methodology direction. If it does not converge, Claude suggests another mode.

### Example: Write a paper

```
You: "Help me write a paper about the impact of declining birth rates
      on private universities in Taiwan"
```

### Example: Review an existing paper

```
You: "Review this paper" (then paste or attach the paper)
```

### Example: Full pipeline (research → write → review → revise → finalize)

```
You: "I want to produce a complete research paper about how agentic AI
      is reshaping student learning outcome measurement"
```

This starts the full 10-stage pipeline, which asks for your confirmation at each stage. A run on a 15,000-word paper costs an estimated US$2.80 to US$7 at December 2026 list prices, depending on the model and before cache discounts ([docs/PERFORMANCE.md](docs/PERFORMANCE.md)). Expect the collaborative work to span hours to days, depending on how closely you review each stage.

## Which mode should I use?

| I want to... | Use this |
|-------------|----------|
| Explore a vague idea | `deep-research` socratic mode — just describe your interest |
| Get a quick literature summary | `deep-research` quick mode |
| Do a systematic review (PRISMA) | `deep-research` systematic-review mode |
| Write a paper from scratch | `academic-paper` full mode |
| Plan a paper chapter by chapter | `academic-paper` plan mode |
| Get my paper reviewed | `academic-paper-reviewer` full mode |
| Go from question to finished paper, confirming each stage | `academic-pipeline` — say "I want a complete research paper" |

## What's next?

- [README](README.md) — what ARS does, what it cannot tell you, and recent changes
- [Using ARS](docs/USAGE.md) — an example for every mode
- [中文版](README.zh-TW.md) — Traditional Chinese version
- [Pipeline showcase](examples/showcase/) — real artifacts from a complete pipeline run
