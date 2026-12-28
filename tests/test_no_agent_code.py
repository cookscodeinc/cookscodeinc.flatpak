# SPDX-FileCopyrightText: Copyright © 2026, Jared W. Cook
# SPDX-License-Identifier: AGPL-3.0-or-later
"""AI management lives in cookscodeinc.ai, never in this collection.

Someone with no AI setup must be able to use this collection unchanged. This file is the same in every collection
that has it. It reads the names and the text of everything in roles, playbooks and plugins, guides left out, and
there is no list of exceptions. Only files that Git tracks are read, so what a build leaves behind is not:

- no file, folder or line says "agent", apart from the programs of that name that have nothing to do with AI (OTHER);
- no account for an AI tool is made or named;
- nothing uses cookscodeinc.ai;
- playbooks/ holds one play for each role and nothing else.

The agent container (ALLOWED) is an app like every other container: its own role and play may name agents, and so may
the two plugins that sign in the programs inside it (ENROLLMENT).
"""

import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = "desktop_commander"
ENROLLMENT = ("claude_code_enrollment.py", "codex_device_enrollment.py")
# Programs and terms that say "agent" and are no AI agent.
OTHER = re.compile(
    r"(?i)\b(ssh|gpg|user|ctrl|control)[-_ ]?agents?(?![a-z])|\bheadplane[-_ ]agent\b|user_agent|cilium[-_](config[-_])?agent"
)
HITS = (
    ("says agent", re.compile(r"(?i)(?<![a-z])agents?(?![a-z])")),
    (
        "names an account for an AI tool",
        re.compile(r"(?i)\b(claude|codex)[-_ ](worker|user|account)\b"),
    ),
    ("uses cookscodeinc.ai", re.compile(r"\bcookscodeinc\.ai\b(?!/)")),
)


# Set by Git for the commands of a hook: they would point Git somewhere else than the folder asked about.
ELSEWHERE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")


def git(root: Path, *args: str) -> bytes:
    env = {key: value for key, value in os.environ.items() if key not in ELSEWHERE}
    return subprocess.run(["git", "-C", str(root), *args], env=env, capture_output=True, check=True).stdout


def tracked(root: Path) -> list[str]:
    """The files Git tracks in roles, playbooks and plugins. Without that list the check fails: it never passes by
    reading nothing."""
    try:
        listed = git(root, "ls-files", "-z", "--", "roles", "playbooks", "plugins")
    except (OSError, subprocess.CalledProcessError) as error:
        why = getattr(error, "stderr", b"") or str(error).encode()
        raise AssertionError(f"Git gave no list of the files in {root}: {why.decode(errors='replace')}") from error
    files = [os.fsdecode(name) for name in listed.split(b"\0") if name]
    assert files, f"Git tracks no file in roles, playbooks or plugins of {root}: nothing would be checked"
    return files


def is_guide(rel: str) -> bool:
    return rel.endswith(".md") or "docs" in rel.split("/")


def found(root: Path) -> dict[str, str]:
    """Every name and every file that is about AI agents, with the reason."""
    hits: dict[str, str] = {}
    allowed = (f"roles/{ALLOWED}/", f"playbooks/{ALLOWED}.yml", *(f"plugins/action/{name}" for name in ENROLLMENT))
    files = tracked(root)
    roles = {rel.split("/")[1] for rel in files if rel.startswith("roles/") and rel.count("/") > 1}
    for rel in files:
        top, path = rel.split("/")[0], root / rel
        if not path.is_file() or rel.startswith(allowed):
            continue
        if top == "playbooks" and not is_guide(rel):
            play = rel.split("/")
            if len(play) != 2 or path.suffix != ".yml" or path.stem not in roles:
                hits[rel] = "is no play of a role"
                continue
        if HITS[0][1].search(OTHER.sub("", rel)):
            hits[rel] = "is named for agents"
            continue
        if is_guide(rel):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            # The play that includes the agent container names it.
            line = OTHER.sub("", line)
            for why, pattern in HITS:
                if match := pattern.search(line):
                    hits[rel] = f"line {number} {why}: {match.group(0)}"
                    break
            if rel in hits:
                break
    return hits


def test_no_agent_code() -> None:
    hits = found(ROOT)
    assert not hits, "Agent code belongs in cookscodeinc.ai, not in this collection. Move it there:\n" + "\n".join(
        f"  {path}: {why}" for path, why in sorted(hits.items())
    )


def planted(tmp_path: Path, files: dict[str, str]) -> set[str]:
    for path, text in {"roles/app/tasks/main.yml": "[]\n", **files}.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text, encoding="utf-8")
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "-f", ".")
    return set(found(tmp_path))


def test_the_check_finds_what_is_planted(tmp_path: Path) -> None:
    files = {
        "roles/app/defaults/main.yml": "app_agent_home: /x\n",
        "roles/app/vars/main.yml": "a: /home/agent/workbench\n",
        "roles/app/files/agent_access.py": "print(1)\n",
        "roles/app/templates/a.j2": "user: codex-worker\n",
        "roles/app/tasks/ai.yml": "- include_role: {name: cookscodeinc.ai.example}\n",
        "playbooks/app_acceptance.yml": "[]\n",
    }
    assert planted(tmp_path, files) == set(files)


def test_the_check_passes_what_is_no_agent_code(tmp_path: Path) -> None:
    files = {
        "roles/app/tasks/more.yml": "a: ssh-agent gpg-agent User-Agent kea-ctrl-agent\n",
        "roles/app/templates/kea-ctrl-agent.conf.j2": "{}\n",
        "roles/app/README.md": "For agents: see cookscodeinc.ai.\n",
        "roles/app/meta/main.yml": "issues: https://example.org/cookscodeinc.ai/issues\n",
        f"roles/{ALLOWED}/defaults/main.yml": "desktop_commander_agent_tools: []\n",
        "playbooks/app.yml": "- hosts: all\n  roles: [app]\n",
        f"plugins/action/{ENROLLMENT[0]}": "# signs in the agent container's program\n",
        "playbooks/README.md": "words\n",
    }
    assert planted(tmp_path, files) == set()


def test_only_what_git_tracks_is_read(tmp_path: Path) -> None:
    root = tmp_path / "collection"
    assert planted(root, {}) == set()
    built = root / "plugins/example.egg-info/SOURCES.txt"
    built.parent.mkdir(parents=True)
    built.write_text("line about an agent\n", encoding="utf-8")
    assert found(root) == {}
    git(root, "add", "-f", "plugins")
    assert set(found(root)) == {"plugins/example.egg-info/SOURCES.txt"}


def test_no_list_from_git_is_a_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    (tmp_path / "galaxy.yml").write_text("name: example\n", encoding="utf-8")
    (tmp_path / "roles/app/tasks").mkdir(parents=True)
    (tmp_path / "roles/app/tasks/main.yml").write_text("[]\n", encoding="utf-8")
    with pytest.raises(AssertionError, match="Git gave no list"):
        found(tmp_path)
    git(tmp_path, "init", "-q")
    with pytest.raises(AssertionError, match="Git tracks no file"):
        found(tmp_path)
