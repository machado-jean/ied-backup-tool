"""Keep the Claude Code guards and the code map working, not only written."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from fnmatch import fnmatchcase
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / ".claude" / "hooks"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="Node.js runs the Claude Code hooks")


def _run_hook(name: str, payload: str, project_dir: Path = ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(
        [NODE, str(HOOKS / name)],
        input=payload,
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(project_dir)},
        timeout=60,
    )


def _command(text: str) -> str:
    return json.dumps({"tool_input": {"command": text}})


@needs_node
@pytest.mark.parametrize(
    "command",
    [
        "git status --short",
        "git diff --color-moved=zebra master -- src/core/storage.py",
        "git --no-pager show HEAD",
    ],
)
def test_reviewer_can_inspect_git(command: str) -> None:
    assert _run_hook("readonly-git.mjs", _command(command)).returncode == 0


@needs_node
@pytest.mark.parametrize(
    "command",
    [
        "git push",
        "git log; git push",
        "git log (Remove-Item x)",
        "git log $(rm x)",
        "git diff > x",
        "git diff --output=x",
        'git diff "--output=x"',
        "git -c core.pager=x log",
        "git diff --ext-diff",
    ],
)
def test_reviewer_cannot_change_anything(command: str) -> None:
    assert _run_hook("readonly-git.mjs", _command(command)).returncode == 2


@needs_node
def test_reviewer_guard_blocks_unreadable_input() -> None:
    assert _run_hook("readonly-git.mjs", "not json").returncode == 2


@needs_node
def test_edit_hook_ignores_files_it_does_not_check(tmp_path: Path) -> None:
    for path in ("docs/HELP.md", str(tmp_path / "outside.py"), "src/missing.py"):
        payload = json.dumps({"tool_input": {"file_path": path}})
        assert _run_hook("lint-edited.mjs", payload).returncode == 0


@pytest.mark.parametrize("tool", ["Bash", "PowerShell"])
def test_force_push_is_denied_in_every_position(tool: str) -> None:
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    denied = settings["permissions"]["deny"]

    def is_denied(command: str) -> bool:
        return any(fnmatchcase(f"{tool}({command})", rule) for rule in denied)

    for command in (
        "git push --force",
        "git push -f origin x",
        "git push origin x --force",
        "git push origin x --force-with-lease",
        "git push origin +x",
    ):
        assert is_denied(command), command
    assert not is_denied("git push -u origin feat/x")


def test_instruction_files_stay_short() -> None:
    limits = {"CLAUDE.md": 200, ".claude/rules/*.md": 60, ".claude/agents/*.md": 80}
    for pattern, limit in limits.items():
        files = list(ROOT.glob(pattern))
        assert files, pattern
        for path in files:
            lines = len(path.read_text(encoding="utf-8").splitlines())
            assert lines <= limit, f"{path.name}: {lines} lines"


def test_code_map_lists_every_module() -> None:
    code_map = (ROOT / "docs" / "code-map.md").read_text(encoding="utf-8")
    modules = [
        path.name
        for folder in ("src", "tests")
        for path in (ROOT / folder).rglob("*.py")
        if path.name != "__init__.py"
    ]
    assert not [name for name in modules if f"{name}`" not in code_map]
