"""Regressions for lost command dispatch and cwd-dependent references."""
from pathlib import Path
import shutil
import json
import os
import subprocess
import re

import pytest

from scripts.check_command_skill_dispatch import check

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def root(tmp_path):
    shutil.copytree(REPO / "commands", tmp_path / "commands")
    for name in ("academic-paper", "academic-paper-reviewer", "academic-pipeline", "deep-research"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "SKILL.md").write_text("skill")
    return tmp_path


def test_shipped_commands_pass_from_unrelated_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert check(REPO) == []


@pytest.mark.parametrize("name", ["ars-citation-check", "ars-full", "ars-reviewer", "ars-revision-coach"])
def test_lost_invocation_fails(root, name):
    path = root / "commands" / f"{name}.md"
    path.write_text(path.read_text().replace("First invoke the Skill tool", "Mention the skill"))
    assert any("missing explicit Skill call" in error for error in check(root))


@pytest.mark.parametrize("reference", ["MODE_REGISTRY.md", "academic-paper/SKILL.md"])
@pytest.mark.parametrize("quote", ["`", ""])
def test_bare_reference_fails_even_when_rooted_reference_remains(root, reference, quote):
    path = root / "commands/ars-citation-check.md"
    path.write_text(path.read_text() + f"\nRead {quote}{reference}{quote}.\n")
    assert any("unrooted plugin reference" in error for error in check(root))


def test_utility_commands_run_from_a_paper_folder(tmp_path):
    # The block as Claude Code fills it in, run where the scripts are not.
    import yaml

    passport = tmp_path / "my passport.yaml"
    passport.write_text(yaml.safe_dump({"literature_corpus": [{"citation_key": "smith2024"}]}))
    env = {**os.environ, "ARS_VERIFICATION_CACHE_PATH": str(tmp_path / "cache.db")}
    # An install path holding characters the shell would act on.
    root = tmp_path / "o'brien $1 `x`\n2"
    root.symlink_to(REPO)
    for name, arguments in (
        ("ars-mark-read", "smith2024 --scope full_text"),
        ("ars-unmark-read", "smith2024"),
        ("ars-cache-invalidate", "smith2024"),
    ):
        text = (REPO / "commands" / f"{name}.md").read_text()
        block = re.search(r"```bash\n(.*?)```", text, re.S).group(1)
        command = (
            block.replace("${CLAUDE_PLUGIN_ROOT}", str(root))
            .replace("$ARGUMENTS", arguments)
            .replace("<path>", str(passport))
        )
        result = subprocess.run(["bash", "-e", "-c", command], cwd=tmp_path, env=env, text=True, capture_output=True)
        assert result.returncode == 0, (name, result.stderr)
    log = yaml.safe_load((tmp_path / "my passport_human_read_log.yaml").read_text())
    assert log["human_read"][0]["citation_key"] == "smith2024"
    assert log["human_read"][0]["rescinded_at"]


def test_wrong_target_fails(root):
    path = root / "commands/ars-citation-check.md"
    path.write_text(path.read_text().replace("academic-research-skills:academic-paper", "academic-research-skills:deep-research"))
    assert any("missing explicit Skill call" in error for error in check(root))


@pytest.mark.parametrize("replacement", ["", "disable-model-invocation: false", "disable-model-invocation: true\ndisable-model-invocation: false"])
def test_command_cannot_compete_with_core_skill(root, replacement):
    path = root / "commands/ars-citation-check.md"
    path.write_text(path.read_text().replace("disable-model-invocation: true", replacement))
    assert any("user-invocable only" in error for error in check(root))


def test_missing_target_file_fails(root):
    (root / "academic-paper/SKILL.md").unlink()
    assert any("target skill file does not exist" in error for error in check(root))


def test_missing_command_does_not_pass_vacuously(root):
    (root / "commands/ars-citation-check.md").unlink()
    assert any("missing command" in error for error in check(root))


def test_new_command_requires_classification(root):
    (root / "commands/ars-new.md").write_text("Trigger a skill.")
    assert any("classify new command" in error for error in check(root))


@pytest.mark.parametrize("source", ["startup", "clear", "resume", "compact"])
def test_session_announce_routes_models_to_core_skills(source):
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_ROOT"}
    result = subprocess.run(
        ["bash", str(REPO / "scripts/announce-ars-loaded.sh")],
        input=json.dumps({"source": source}), text=True, capture_output=True,
        env=env, check=True,
    )
    context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "mode slash commands above are for the user to type" in context
    for target in ("academic-paper", "academic-paper-reviewer", "deep-research", "academic-pipeline", "sr-screener"):
        assert f"academic-research-skills:{target}" in context
    assert "Requests outside academic research and writing do not invoke ARS" in context


@pytest.mark.parametrize("source", ["startup", "clear", "resume", "compact", "fork"])
def test_session_announce_lists_plugin_agents_by_their_names(source):
    # #1168: the resume/compact form kept the pre-#1037 names.
    import yaml

    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_ROOT"}
    result = subprocess.run(
        ["bash", str(REPO / "scripts/announce-ars-loaded.sh")],
        input=json.dumps({"source": source}), text=True, capture_output=True,
        env=env, check=True,
    )
    context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    lists = re.findall(r"Plugin agents(?: \([^)]*\))?: ([^.\n]+)\.", context)
    assert len(lists) == 1
    names = [
        yaml.safe_load(path.read_text().split("---", 2)[1])["name"]
        for path in (REPO / "agents").glob("*.md")
    ]
    assert sorted(lists[0].split(", ")) == sorted(names)


def test_citation_grader_matches_only_core_skill_name():
    import yaml

    paths = sorted((REPO / "plugin-evals-citation-check").glob("*/graders/skill-fired.md"))
    # Cases 01–06 and 09–11 ship a skill-fired grader.
    assert len(paths) == 9
    assert {
        "09-numeric-authorsorted-unnamed",
        "10-ieee-same-source-twice",
        "11-chicago-nb-en-ibid-notes",
    } <= {path.parent.parent.name for path in paths}
    for path in paths:
        grader = yaml.safe_load(path.read_text().split("---", 2)[1])
        pattern = grader["input_match"]
        assert re.search(pattern, json.dumps({"skill": "academic-research-skills:academic-paper"}))
        for name in ("ars-citation-check", "academic-paper-reviewer", "academic-pipeline"):
            assert not re.search(pattern, json.dumps({"skill": f"academic-research-skills:{name}"}))
