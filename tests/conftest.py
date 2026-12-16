"""
Shared pytest fixtures: temporary Git repository and fake Speckit layout.
"""
import hashlib
import json
import os
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml
from packaging.version import Version

from specops import __version__, compat, ledger, specifycli

# Product directive templates — the single source for both delivery paths
# (native extension hooks and legacy marker-block injection).
DIRECTIVES_DIR = (
    Path(__file__).resolve().parents[1] / "src" / "specops" / "templates" / "directives"
)


def directive_path(name: str) -> Path:
    """Path of a product directive template (e.g. ``directive_path("implement")``)."""
    return DIRECTIVES_DIR / f"{name}.md"


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register the golden-capture record flag (Feature 018 behavior freeze).

    Declared in the tests-root conftest (not ``tests/golden/conftest.py``) so it is
    honoured both by a scoped ``pytest tests/golden`` run and the full ``pytest tests/``
    suite — a non-root conftest's ``pytest_addoption`` is skipped when the full tree
    is collected.
    """
    parser.addoption(
        "--golden-record", action="store_true", default=False,
        help="Record golden captures instead of diffing against them (Feature 018).",
    )


@pytest.fixture()
def tmp_git_repo(tmp_path: Path) -> Path:
    """Return a path to a freshly initialised Git repository."""
    subprocess.run(["git", "init", str(tmp_path)], check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=tmp_path, check=True, capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test"],
        cwd=tmp_path, check=True, capture_output=True,
    )
    readme = tmp_path / "README.md"
    readme.write_text("# test\n")
    subprocess.run(["git", "add", "README.md"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "initial"],
        cwd=tmp_path, check=True, capture_output=True,
    )
    return tmp_path


@pytest.fixture()
def compat_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pin the CLI-compat gate to satisfied, independent of the ambient install."""
    monkeypatch.setattr(compat, "installed_version", lambda: compat.MIN_CLI_VERSION)


@pytest.fixture()
def fake_speckit_repo(tmp_git_repo: Path) -> Path:
    """
    Return a Git repo with a minimal Speckit layout (Claude skills mode,
    invoke separator '-') including integration.json and a claude manifest.
    """
    root = tmp_git_repo

    # Speckit core dirs
    (root / ".specify" / "templates").mkdir(parents=True)
    (root / ".specify" / "integrations").mkdir(parents=True)

    # Claude skills prompts (full layout: specify, plan, tasks, implement)
    (root / ".claude" / "skills" / "speckit-specify").mkdir(parents=True)
    (root / ".claude" / "skills" / "speckit-plan").mkdir(parents=True)
    (root / ".claude" / "skills" / "speckit-tasks").mkdir(parents=True)
    (root / ".claude" / "skills" / "speckit-implement").mkdir(parents=True)
    # speckit-taskstoissues shares the 'speckit-tasks' prefix — kept in the
    # fixture so resolution must not confuse it with the tasks prompt.
    (root / ".claude" / "skills" / "speckit-taskstoissues").mkdir(parents=True)
    (root / ".claude" / "skills" / "speckit-specify" / "SKILL.md").write_text("# specify prompt\n")
    (root / ".claude" / "skills" / "speckit-plan" / "SKILL.md").write_text("# plan prompt\n")
    (root / ".claude" / "skills" / "speckit-tasks" / "SKILL.md").write_text("# tasks prompt\n")
    (root / ".claude" / "skills" / "speckit-taskstoissues" / "SKILL.md").write_text(
        "# taskstoissues prompt\n"
    )
    (root / ".claude" / "skills" / "speckit-implement" / "SKILL.md").write_text(
        "# implement prompt\n"
    )

    # Speckit integration records
    integration = {
        "installed_integrations": ["claude"],
        "integration_settings": {"claude": {"invoke_separator": "-"}},
    }
    (root / ".specify" / "integration.json").write_text(json.dumps(integration))

    manifest = {
        "integration": "claude",
        "files": {
            ".claude/skills/speckit-specify/SKILL.md": "-",
            ".claude/skills/speckit-plan/SKILL.md": "-",
            ".claude/skills/speckit-tasks/SKILL.md": "-",
            ".claude/skills/speckit-taskstoissues/SKILL.md": "-",
            ".claude/skills/speckit-implement/SKILL.md": "-",
        },
    }
    (root / ".specify" / "integrations" / "claude.manifest.json").write_text(
        json.dumps(manifest)
    )

    # feature.json pointing to specs/001-demo
    (root / "specs" / "001-demo").mkdir(parents=True)
    (root / ".specify" / "feature.json").write_text(
        json.dumps({"feature_directory": "specs/001-demo"})
    )

    return root


@pytest.fixture()
def ledger_in_review(tmp_git_repo: Path) -> Path:
    """Feature repo with status.yaml at REVIEW phase, one open review cycle."""
    root = tmp_git_repo
    (root / ".specify" / "templates").mkdir(parents=True)
    (root / ".specify" / "feature.json").write_text(
        json.dumps({"feature_directory": "specs/001-review-test"})
    )
    feature_dir = root / "specs" / "001-review-test"
    # Re-expressed via the shared v1 builder (Feature 018 US3, T029) — one ledger factory.
    make_v1_ledger(
        feature_dir, feature="001-review-test", phase="REVIEW",
        review_cycles=[
            {"round": 1, "started_at": "2026-07-05", "completed_at": None, "result": None},
        ],
    )
    return root


def read_ledger(feature_dir: Path) -> dict:
    """Read and return the ledger YAML from feature_dir/status.yaml."""
    return yaml.safe_load((feature_dir / "status.yaml").read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Context Map (Feature 008) fixtures
# ---------------------------------------------------------------------------

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "context_maps"


@pytest.fixture()
def context_map_repo(tmp_git_repo: Path) -> Path:
    """A git repo with a `.specify/` (+ specops/) layout but no map yet."""
    (tmp_git_repo / ".specify" / "templates").mkdir(parents=True)
    (tmp_git_repo / ".specify" / "specops").mkdir(parents=True)
    return tmp_git_repo


def write_map(root: Path, data: object) -> Path:
    """Write a context map (dict → YAML, or a raw string) to its canonical path."""
    from specops import contextmap

    p = contextmap.map_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    text = data if isinstance(data, str) else yaml.dump(data)
    p.write_text(text, encoding="utf-8")
    return p


def load_map_fixture(name: str) -> str:
    """Return the text of a named fixture under tests/fixtures/context_maps/."""
    return (FIXTURES_DIR / name).read_text(encoding="utf-8")


def write_profiles(root: Path, data: object) -> Path:
    """Write a gate-profile config (dict → YAML, or a raw string) to its path (Feature 012)."""
    from specops import gateprofiles

    p = gateprofiles.profiles_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    text = data if isinstance(data, str) else yaml.dump(data)
    p.write_text(text, encoding="utf-8")
    return p


def snapshot_tree(root: Path) -> dict[str, bytes]:
    """Byte-snapshot every file under *root* (excluding `.git`) for read-only assertions.

    Feature 012 T004: shared helper for asserting a read-only command mutates neither
    the ledger nor the config (before/after byte-compare), reused by US3/polish tests.
    """
    snap: dict[str, bytes] = {}
    for f in sorted(root.rglob("*")):
        if f.is_file() and ".git" not in f.parts:
            snap[str(f.relative_to(root))] = f.read_bytes()
    return snap


# ---------------------------------------------------------------------------
# End-to-End Traceability (Feature 010) builders
# ---------------------------------------------------------------------------


def git(root: Path, *args: str) -> str:
    out = subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    )
    return out.stdout.strip()


def cli(root: Path, *args: str) -> subprocess.CompletedProcess:
    """Invoke the ``specops`` CLI in-process via Typer's CliRunner (Feature 018 US4).

    Returns a :class:`subprocess.CompletedProcess`-compatible object
    (``returncode``/``stdout``/``stderr``, streams separated) so call sites read exactly
    as the retired ``subprocess.run(["specops", …])`` path did — but without spawning a
    Python interpreter per call (the SC-005 speed win). Real exit codes, stream
    separation, and console encoding stay covered by the ``@pytest.mark.subprocess``
    smoke set (tests/integration/test_cli_smoke.py)."""
    import os

    from typer.testing import CliRunner

    from specops.cli import app

    cwd = os.getcwd()
    os.chdir(root)
    try:
        result = CliRunner().invoke(app, [str(a) for a in args])
    finally:
        os.chdir(cwd)
    return subprocess.CompletedProcess(
        args=["specops", *args], returncode=result.exit_code,
        stdout=result.stdout, stderr=result.stderr,
    )


def make_trace_ledger(
    *, feature: str, branch: str, baseline: str,
    tasks: list | None = None, review_cycles: list | None = None,
    acknowledgements: list | None = None, phase: str = "REVIEW",
) -> dict:
    """Build a v4 ledger dict for trace fixtures (deterministic, no I/O)."""
    return {
        "schema_version": 4,
        "revision": 1,
        "feature": feature,
        "branch": branch,
        "baseline": baseline,
        "workflow_lane": "full",
        "created_at": "2026-07-21T00:00:00+00:00",
        "updated_at": "2026-07-21T00:00:00+00:00",
        "current_phase": phase,
        "recovery": {
            "active_task": None, "last_commit": None, "blockers": [],
            "last_consistent_revision": 1, "last_consistent_at": "2026-07-21T00:00:00+00:00",
            "migrated_from_backup": None,
        },
        "tasks": tasks or [],
        "review_cycles": review_cycles or [],
        "acknowledgements": acknowledgements or [],
        "workflow": {"skipped_steps": []},
    }


def make_task(tid: str, *, status: str = "DONE", evidence: str | None = "CLI_LOG:ok",
              commits: list | None = None, context_ids: list | None = None,
              digest: str | None = None) -> dict:
    """Build a v4 task record."""
    prov = (
        {"map": "present", "digest": digest or "d", "context_ids": context_ids, "output_version": 1}
        if context_ids is not None else {"map": "none"}
    )
    return {
        "id": tid, "status": status, "started_commit": "0" * 40,
        "commits": commits or [], "evidence": evidence, "completed_at": None,
        "context_provenance": prov,
    }


@pytest.fixture()
def trace_repo(tmp_git_repo: Path):
    """A git feature repo with a v4 ledger whose baseline is the scaffolding commit.

    Returns a builder callable: ``build(plan_paths=..., tasks=..., acks=...,
    changed={path: 'content'}, spec_scs=..., tasks_md=...)`` → the repo root, with
    the changed files committed and the ledger baseline anchored so the effective
    diff is exactly the ``changed`` set.
    """
    root = tmp_git_repo
    (root / ".specify" / "templates").mkdir(parents=True)
    (root / ".specify" / "feature.json").write_text(
        json.dumps({"feature_directory": "specs/001-demo"})
    )
    feature_dir = root / "specs" / "001-demo"
    feature_dir.mkdir(parents=True)

    def build(*, plan_paths=(), spec_scs=("SC-001",), tasks_md_tasks=(),
              tasks=None, review_cycles=None, acks=None, changed=None):
        spec = "\n".join(f"- **{sc}**: measurable outcome." for sc in spec_scs)
        (feature_dir / "spec.md").write_text("# Spec\n\n## Success Criteria\n\n" + spec + "\n")
        plan_lines = "\n".join(f"- `{p}` (create)" for p in plan_paths)
        (feature_dir / "plan.md").write_text("# Plan\n\n" + plan_lines + "\n")
        (feature_dir / "tasks.md").write_text("# Tasks\n\n" + "\n".join(tasks_md_tasks) + "\n")
        git(root, "add", "-A")
        git(root, "commit", "-m", "scaffolding")
        baseline = git(root, "rev-parse", "HEAD")
        ledger = make_trace_ledger(
            feature="001-demo", branch=git(root, "rev-parse", "--abbrev-ref", "HEAD"),
            baseline=baseline, tasks=tasks, review_cycles=review_cycles,
            acknowledgements=acks,
        )
        (feature_dir / "status.yaml").write_text(yaml.dump(ledger))
        for path, content in (changed or {}).items():
            fp = root / path
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(content)
        if changed:
            git(root, "add", "-A")
            git(root, "commit", "-m", "work")
        return root

    return build


# ---------------------------------------------------------------------------
# Structured Corrective Handoff (Feature 011) builders
# ---------------------------------------------------------------------------


def make_finding(
    fid: str, *, severity: str = "blocking", state: str = "OPEN", rule: str = "R1",
    file: str = "src/a.py", line: int | None = 1, action: str = "do the thing",
    expected_evidence: str = "a unit test", closure: str = "the test passes",
    task: str | None = None, commits: list | None = None, evidence: str | None = None,
) -> dict:
    """Build a v5 finding record (nested under a review cycle's handoff)."""
    return {
        "id": fid, "severity": severity, "rule": rule, "file": file, "line": line,
        "action": action, "expected_evidence": expected_evidence,
        "closure_criteria": closure, "state": state,
        "task": task, "commits": commits or [], "evidence": evidence,
        "fixed_at": None, "verified_at": None,
    }


def make_cycle(
    *, round: int = 1, result: str | None = None, authorized_paths: list | None = None,
    findings: list | None = None, closed_at: str | None = None,
    started_at: str | None = "2026-07-22T00:00:00+00:00",
) -> dict:
    """Build a review-cycle record, optionally carrying a v5 handoff.

    A handoff is attached only when ``findings`` or ``authorized_paths`` is given
    (mirrors production: absence of a handoff == zero structured findings).
    """
    cycle: dict = {
        "round": round, "started_at": started_at, "completed_at": None,
        "result": result, "context_provenance": {"map": "none"},
    }
    if findings is not None or authorized_paths is not None:
        cycle["handoff"] = {
            "authorized_paths": authorized_paths or [],
            "closed_at": closed_at,
            "findings": findings or [],
        }
    return cycle


@pytest.fixture()
def handoff_repo(tmp_git_repo: Path):
    """A git feature repo with a v5 ledger at REVIEW carrying review cycles.

    Returns ``build(*, tasks=..., review_cycles=..., phase="REVIEW")`` → repo root,
    with the baseline anchored to the scaffolding commit (identity check passes)
    and the ledger at schema v5.
    """
    root = tmp_git_repo
    (root / ".specify" / "templates").mkdir(parents=True)
    (root / ".specify" / "feature.json").write_text(
        json.dumps({"feature_directory": "specs/001-demo"})
    )
    feature_dir = root / "specs" / "001-demo"
    feature_dir.mkdir(parents=True)

    def build(*, tasks=None, review_cycles=None, phase="REVIEW",
              spec_scs=("SC-001",), tasks_md_tasks=()):
        (feature_dir / "spec.md").write_text(
            "# Spec\n\n## Success Criteria\n\n"
            + "\n".join(f"- **{sc}**: measurable." for sc in spec_scs) + "\n")
        (feature_dir / "plan.md").write_text("# Plan\n")
        (feature_dir / "tasks.md").write_text("# Tasks\n\n" + "\n".join(tasks_md_tasks) + "\n")
        git(root, "add", "-A")
        git(root, "commit", "-m", "scaffolding")
        baseline = git(root, "rev-parse", "HEAD")
        led = make_trace_ledger(
            feature="001-demo",
            branch=git(root, "rev-parse", "--abbrev-ref", "HEAD"),
            baseline=baseline, tasks=tasks,
            review_cycles=review_cycles if review_cycles is not None else [make_cycle()],
            phase=phase,
        )
        led["schema_version"] = ledger.CURRENT_SCHEMA
        (feature_dir / "status.yaml").write_text(yaml.dump(led))
        return root

    return build


def head_commit(root: Path) -> str:
    """Return the current HEAD sha of the repo at *root* (for finding-fix links)."""
    return git(root, "rev-parse", "HEAD")


# ---------------------------------------------------------------------------
# Diagnostics and Machine Reports (Feature 014) fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def doctor_healthy_repo(fake_speckit_repo: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A fully-healthy repo where every `specops doctor` domain reports `ok`.

    Builds on the fake Speckit layout (git + Spec Kit + resolvable claude integration)
    and adds: a registered SpecOps extension, valid specops.json, a valid gate-profile
    whose command (`git`) is always resolvable on PATH, and a current-schema ledger whose
    identity is anchored to HEAD (so reconcile and identity checks pass).
    """
    root = fake_speckit_repo
    register_extension(root)
    registry = root / ".specify" / "workflows" / "workflow-registry.json"
    registry.parent.mkdir(parents=True, exist_ok=True)
    registry.write_text(json.dumps({"workflows": {"specops": {}, "specops-lite": {}}}))
    # Independent of the Spec Kit on this machine; the `speckit` tests use the real one.
    monkeypatch.setattr(specifycli, "unmet_speckit_cli", lambda: None)
    (root / "specops.json").write_text(
        json.dumps({"test_command": "git --version", "lint_command": ""})
    )
    (root / ".specify" / "specops").mkdir(parents=True, exist_ok=True)
    (root / ".specify" / "specops" / "gate-profiles.yaml").write_text(
        "output_version: 1\n"
        "profiles:\n"
        "  - name: smoke\n"
        "    command: git --version\n"
        "    applies: {always: true}\n"
        "    timeout: 60\n"
    )
    feature_dir = root / "specs" / "001-demo"
    (feature_dir / "spec.md").write_text("# Spec\n")
    git(root, "add", "-A")
    git(root, "commit", "-m", "scaffold")
    baseline = git(root, "rev-parse", "HEAD")
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD")
    led = make_trace_ledger(
        feature="001-demo", branch=branch, baseline=baseline, phase="IMPLEMENT"
    )
    led["schema_version"] = ledger.CURRENT_SCHEMA
    (feature_dir / "status.yaml").write_text(yaml.dump(led))
    return root


def write_second_feature(root: Path, *, schema_version: int = 99) -> Path:
    """Add a SECOND, deliberately-broken feature ledger (default: too-new schema).

    Used to prove `specops doctor` is scoped to the active feature only (FR-012a): the
    active feature stays `specs/001-demo`; this ledger must never be inspected.
    """
    other = root / "specs" / "002-other"
    other.mkdir(parents=True, exist_ok=True)
    (other / "status.yaml").write_text(
        yaml.dump({"schema_version": schema_version, "feature": "002-other",
                   "branch": "main", "current_phase": "PLAN", "tasks": [], "review_cycles": []})
    )
    return other


# ---------------------------------------------------------------------------
# Ledger v2 (Feature 006) synthetic ledger factories
# ---------------------------------------------------------------------------


def make_v1_ledger(
    feature_dir: Path,
    *,
    feature: str | None = None,
    branch: str = "main",
    baseline: str = "abc1234",
    phase: str = "SPECIFY",
    tasks: list | None = None,
    review_cycles: list | None = None,
) -> dict:
    """Write a v1-shaped ledger (no schema_version, date-only timestamps) and return it."""
    feature_dir.mkdir(parents=True, exist_ok=True)
    data = {
        "feature": feature or feature_dir.name,
        "branch": branch,
        "baseline": baseline,
        "created_at": "2026-07-05",
        "updated_at": "2026-07-05",
        "current_phase": phase,
        "recovery": {"active_task": None, "last_commit": None, "blockers": []},
        "tasks": tasks or [],
        "review_cycles": review_cycles or [],
    }
    (feature_dir / "status.yaml").write_text(yaml.dump(data))
    return data


# ---------------------------------------------------------------------------
# Feature 009 — Context-Aware Planning and Impact builders
# ---------------------------------------------------------------------------

# A small dependency-graph map reused by 009 tests: web -> api -> config.
# Reverse dependents of `config` = {api, web}; of `api` = {web}.
DEP_GRAPH_MAP = {
    "schema_version": 1,
    "contexts": [
        {"id": "api", "match": ["src/api/**"],
         "reads": {"base": ["src/api"], "plan": ["docs/api.md", "src/api"]},
         "dependencies": ["config"], "gates": ["contract-tests"], "risk": {"tier": "high"}},
        {"id": "web", "match": ["src/web/**"],
         "reads": {"base": ["src/web"]}, "dependencies": ["api"]},
        {"id": "config", "match": ["src/config/**"],
         "reads": {"base": ["src/config"]}},
    ],
}


def context_provenance_of(record: dict) -> object:
    """Return a task/review-cycle record's ``context_provenance`` (or None)."""
    return record.get("context_provenance")


def make_v2_ledger(feature_dir: Path, *, revision: int = 1, **kwargs: object) -> dict:
    """Write a valid v2-shaped ledger and return it."""
    data = make_v1_ledger(feature_dir, **kwargs)  # type: ignore[arg-type]
    ts = "2026-07-05T00:00:00+00:00"
    data["schema_version"] = 2
    data["revision"] = revision
    data["workflow_lane"] = "full"
    data["active_artifact"] = "spec.md"
    data["created_at"] = ts
    data["updated_at"] = ts
    data["recovery"].update(
        {
            "last_consistent_revision": revision,
            "last_consistent_at": ts,
            "migrated_from_backup": None,
        }
    )
    (feature_dir / "status.yaml").write_text(yaml.dump(data))
    return data


# ---------------------------------------------------------------------------
# Spec Kit Extension Package (Feature 029) — the real `specify`, in throwaway projects
# ---------------------------------------------------------------------------
# Never install the `hermes` integration in a test: it writes to the home folder.


def pytest_report_header() -> str:
    """Name the Spec Kit under test — the same suite runs at the floor and at the latest."""
    return f"spec kit: {specifycli.version() or 'not installed'}"


@pytest.fixture(scope="session")
def specify_bin() -> str:
    """The real `specify`; skips without it, unless SPECOPS_REQUIRE_SPECKIT=1 (CI)."""
    if specifycli.unmet_speckit_cli() is None:
        return str(specifycli.find())
    if os.environ.get("SPECOPS_REQUIRE_SPECKIT") == "1":
        pytest.fail(f"a supported `specify` is required: {specifycli.unmet_speckit_cli()}")
    pytest.skip("needs the real `specify` executable (uv tool install specify-cli)")


def has_none_integration() -> bool:
    """The `none` integration does not exist at the 0.15.1 floor."""
    return Version(specifycli.version() or "0") >= Version("1.0")


def _speckit_project(root: Path, integration: str) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init")
    # A commit may start `git gc` in the background, which rewrites .git/objects while
    # `speckit_repo` is copying it.
    git(root, "config", "gc.auto", "0")
    git(root, "config", "maintenance.auto", "false")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    specifycli.run(
        root, "init", "--here", "--force", "--integration", integration, "--script", "sh",
        "--ignore-agent-tools",  # CI has no `claude` command
    )
    return root


@pytest.fixture(scope="session")
def _speckit_base(specify_bin: str, tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = _speckit_project(tmp_path_factory.mktemp("speckit") / "base", "claude")
    specifycli.run(root, "integration", "install", "gemini")
    if has_none_integration():
        specifycli.run(root, "integration", "install", "none")
    git(root, "add", "-A")
    git(root, "commit", "-m", "spec kit project")
    return root


@pytest.fixture()
def speckit_repo(_speckit_base: Path, tmp_path: Path) -> Path:
    """A real Spec Kit project: Claude Code (default), Gemini and, where it exists, `none`."""
    root = tmp_path / "project"
    shutil.copytree(_speckit_base, root, symlinks=True)
    return root


def tree_digest(root: Path) -> dict[str, tuple[str, int]]:
    """Path → (content hash or link target, permission bits) for everything but `.git`."""
    digest: dict[str, tuple[str, int]] = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if rel.parts[0] == ".git" or (path.is_dir() and not path.is_symlink()):
            continue
        content = (
            f"-> {os.readlink(path)}" if path.is_symlink()
            else hashlib.sha256(path.read_bytes()).hexdigest()
        )
        digest[rel.as_posix()] = (content, path.lstat().st_mode & 0o777)
    return digest


class FakeSpecify:
    """Records `specify` calls; optionally delegates to the real one and fails at one."""

    def __init__(self, real: Callable[..., str] | None = None) -> None:
        self.calls: list[tuple[str, ...]] = []
        self.fail_at: int | None = None
        self._real = real

    def __call__(self, root: Path, *args: str) -> str:
        self.calls.append(args)
        if self.fail_at is not None and len(self.calls) > self.fail_at:
            raise specifycli.SpecifyError(f"'specify {' '.join(args)}' failed: injected")
        return self._real(root, *args) if self._real else ""


@pytest.fixture()
def flaky_specify(monkeypatch: pytest.MonkeyPatch, specify_bin: str) -> FakeSpecify:
    """The real `specify`, recorded, failing from call number `fail_at` on (0-based)."""
    fake = FakeSpecify(specifycli.run)
    monkeypatch.setattr(specifycli, "run", fake)
    return fake


def hook_command(point: str) -> tuple[dict, str]:
    """The package's hook at *point* and the text of the command it invokes."""
    from specops import package

    hook = package.manifest()["hooks"][point]
    command = next(c for c in package.COMMANDS if c.name == hook["command"])
    return hook, package.command_text(command)


def register_extension(root: Path, **entry: object) -> None:
    """Make Spec Kit's registry list SpecOps, without installing anything."""
    path = root / ".specify" / "extensions" / ".registry"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"extensions": {"specops": {
        "enabled": True, "version": __version__,
        "registered_commands": {"claude": ["speckit.specops.review"]}, **entry,
    }}}))


_LAYOUT_014 = Path(__file__).parent / "fixtures" / "layout-0.14"


def _in_progress(root: Path) -> None:
    """What a migration must keep: a ledger in progress, configuration, another extension."""
    make_v1_ledger(root / "specs" / "001-demo", feature="001-demo")
    (root / ".specify" / "feature.json").write_text(
        json.dumps({"feature_directory": "specs/001-demo"})
    )
    specifycli.run(root, "extension", "add", "git")


def add_native_014(root: Path) -> None:
    """Add what `specops extension install` 0.14.1 wrote, keeping other extensions' hooks."""
    manifest = root / ".specify" / "extensions.yml"
    other = yaml.safe_load(manifest.read_text()) if manifest.is_file() else {}
    shutil.copytree(_LAYOUT_014 / "native", root, dirs_exist_ok=True)
    data = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    for point, entries in (other.get("hooks") or {}).items():
        data["hooks"][point] = entries + data["hooks"].get(point, [])
    manifest.write_text(
        yaml.safe_dump({**other, **data}, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    registry = root / ".specify" / "workflows" / "workflow-registry.json"
    listed = json.loads(registry.read_text())
    listed["workflows"].update(
        json.loads((_LAYOUT_014 / "workflow-registry-entries.json").read_text())
    )
    registry.write_text(json.dumps(listed, indent=2))


def add_marker_014(root: Path) -> None:
    """Add what `specops init` 0.14.1 wrote: blocks in the prompts, and the review files."""
    for role in ("specify", "plan", "tasks", "implement"):
        block = (_LAYOUT_014 / "blocks" / f"{role}.md").read_bytes()
        for prompt in (
            root / ".claude" / "skills" / f"speckit-{role}" / "SKILL.md",
            root / ".gemini" / "commands" / f"speckit.{role}.toml",
        ):
            prompt.write_bytes(prompt.read_bytes() + block)
    for rel in (".claude/skills/specops-review/SKILL.md", ".gemini/commands/specops.review.toml",
                "specops.json"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(_LAYOUT_014 / "native" / rel, root / rel)


@pytest.fixture(params=["native", "legacy", "native+legacy"])
def old_project(request: pytest.FixtureRequest, speckit_repo: Path) -> tuple[Path, str, dict]:
    """A 0.14.1 project in each old layout: (root, state, digest before SpecOps)."""
    _in_progress(speckit_repo)
    clean = tree_digest(speckit_repo)
    if "native" in request.param:
        add_native_014(speckit_repo)
    if "legacy" in request.param:
        add_marker_014(speckit_repo)
    return speckit_repo, request.param, clean
