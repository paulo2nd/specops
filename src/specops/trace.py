"""End-to-end traceability (Feature 010).

Materializes a deterministic trace — success criterion → task → contexts/paths →
commits → evidence → review findings → corrections — out of the Git-verifiable
ledger (Feature 006) and context provenance (Feature 009), and classifies every
**effective-diff** path as ``planned`` / ``discovered-and-acknowledged`` /
``unexplained`` so review blocks only unexplained drift.

Read commands (``classify``/``report``/``validate``) never mutate state. The sole
state-changing action (``acknowledge``) routes through the ledger's atomic +
revision-CAS write via :mod:`specops.status`. No Spec Kit primitive is
reimplemented and no language-specific parser is added — the trace is a *read*.
"""
from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from specops import contextmap, findings, gitops, ledger, records, speckit, status
from specops.errors import SpecopsError

# --- Versioned JSON contract (FR-014) --------------------------------------
OUTPUT_VERSION = 1

# --- Path classes (closed set, FR-003) -------------------------------------
PLANNED = "planned"
DISCOVERED = "discovered-and-acknowledged"
UNEXPLAINED = "unexplained"

# --- Status vocabulary (R8) ------------------------------------------------
TRACE_OK = "trace_ok"
DRIFT_CLEAN = "drift_clean"
DRIFT_BLOCKED = "drift_blocked"
TRACE_INCOMPLETE = "trace_incomplete"
ACK_RECORDED = "ack_recorded"
ACK_IDEMPOTENT = "ack_idempotent"
ACK_ALREADY_PLANNED = "ack_already_planned"
ACK_CONFLICT = "ack_conflict"
ACK_UNKNOWN_TASK = "ack_unknown_task"
LINK_RECORDED = "link_recorded"
LINK_IDEMPOTENT = "link_idempotent"
LINK_UNKNOWN_TASK = "link_unknown_task"
LINK_BAD_COMMIT = "link_bad_commit"
USAGE_ERROR = "usage_error"

# outcome class per status: pass(0) / gate-rejection(1) / infra-error(2)
from specops import outcome  # noqa: E402  (imported after constants for clarity)

_CLASS_FOR_STATUS = {
    TRACE_OK: outcome.PASS,
    DRIFT_CLEAN: outcome.PASS,
    ACK_RECORDED: outcome.PASS,
    ACK_IDEMPOTENT: outcome.PASS,
    ACK_ALREADY_PLANNED: outcome.PASS,
    LINK_RECORDED: outcome.PASS,
    LINK_IDEMPOTENT: outcome.PASS,
    DRIFT_BLOCKED: outcome.GATE_REJECTION,
    TRACE_INCOMPLETE: outcome.GATE_REJECTION,
    USAGE_ERROR: outcome.INFRA_ERROR,
    ACK_CONFLICT: outcome.INFRA_ERROR,
    ACK_UNKNOWN_TASK: outcome.INFRA_ERROR,
    LINK_UNKNOWN_TASK: outcome.INFRA_ERROR,
    LINK_BAD_COMMIT: outcome.INFRA_ERROR,
}

# SpecOps/Speckit-managed artifact paths are methodology state, not product drift.
# They are excluded from effective-diff classification so the drift gate never
# false-blocks on its own bookkeeping (e.g. status.yaml changes on every task
# close) — required for SC-003. Only the ACTIVE feature's own directory under
# specs/ is excluded (not all of specs/), so a repo that stores product under a
# top-level specs/ (e.g. OpenAPI specs) is still classified.
_MANAGED_PREFIXES = (".specify/",)
_MANAGED_FILES = ("specops.json",)
# The agent commands SpecOps installs in each integration, whatever its folder and
# separator, and the review command up to 0.14.x. Installing, updating or migrating SpecOps
# changes them in the middle of a feature (Feature 029). Only command formats match, so
# product code cannot hide behind the name.
_MANAGED_COMMAND_RE = re.compile(
    r"(^|/)(speckit([^A-Za-z0-9/])specops\3[a-z-]+|specops[^A-Za-z0-9/]review)"
    r"(/SKILL\.md|(\.(agent|prompt))?\.(md|mdc|toml|yaml))$"
)


def norm_path(path: str) -> str:
    """Normalize a repo-relative path to match Git's reporting (``./a`` → ``a``).

    User-supplied paths (``--path``, ``acknowledge <path>``, plan declarations)
    are normalized so they compare equal to the paths Git reports; without this an
    acknowledgement of ``./src/foo.py`` would be recorded but never match
    ``src/foo.py`` in classification.
    """
    return posixpath.normpath(path.strip())


def is_managed(path: str, feature_name: str | None = None) -> bool:
    if path in _MANAGED_FILES or path.startswith(_MANAGED_PREFIXES):
        return True
    if _MANAGED_COMMAND_RE.search(path):
        return True
    return feature_name is not None and path.startswith(f"specs/{feature_name}/")


class TraceResult(outcome.CommandResult):
    """A trace command's outcome — the shared :class:`outcome.CommandResult` carrying
    this module's status→class map (mirrors :class:`contextmap.CommandResult`)."""

    _CLASS_MAP = _CLASS_FOR_STATUS


# ---------------------------------------------------------------------------
# Effective diff + baseline (R1)
# ---------------------------------------------------------------------------


def _feature_dir(root: Path) -> Path | None:
    return speckit.resolve_feature_dir(root)


def resolve_baseline(root: Path, repo: gitops.Repository) -> str | None:
    """Return the effective-diff baseline commit, or None when unresolvable (R1).

    The ledger-recorded baseline (Feature 006) is authoritative; when absent, fall
    back to the merge-base of HEAD with the default branch (``main`` then
    ``master``). None means "cannot derive" → the caller reports a usage error.
    """
    try:
        baseline = status.read_baseline(root)
    except SpecopsError:
        baseline = ""
    if baseline and gitops.commit_exists(repo, baseline):
        return baseline
    # No ledger baseline: fall back to the merge-base with the default branch.
    # Try the remote's advertised default (origin/HEAD → e.g. develop/trunk)
    # first, then the common local names, so a non-main/master default resolves.
    candidates: list[str] = []
    # origin/HEAD not advertised → None; fall through to the local names.
    ref = gitops.symbolic_ref(repo, "refs/remotes/origin/HEAD")
    if ref:
        candidates.append(ref)
    candidates += ["main", "master"]
    for default in candidates:
        # None when the candidate ref is absent or HEAD is unborn — skip it.
        base = gitops.merge_base(repo, default, "HEAD")
        if base:
            return base
    return None


def _name_status(repo: gitops.Repository, baseline: str) -> list[tuple[str, str]]:
    """Return [(change, path)] for baseline..HEAD, rename-decomposed (R1).

    Delegates to the single diff invocation in :func:`gitops.effective_diff_status`
    and maps Git's status letters to human words.
    """
    mapping = {"A": "added", "D": "removed"}
    return [
        (mapping.get(code, "modified"), norm_path(path))
        for code, path in gitops.effective_diff_status(repo, baseline, "HEAD")
    ]


# ---------------------------------------------------------------------------
# Plan-declared topology (reused from Feature 004/009 parsers)
# ---------------------------------------------------------------------------


def _plan_text(root: Path) -> str:
    fd = _feature_dir(root)
    plan = (fd / "plan.md") if fd is not None else Path("plan.md")
    return plan.read_text(encoding="utf-8") if plan.is_file() else ""


def _planned_paths(plan_text: str) -> set[str]:
    return {norm_path(p) for (p, _action) in _iter_plan_paths(plan_text)}


def _iter_plan_paths(plan_text: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for line in plan_text.splitlines():
        parsed = speckit.parse_plan_path_action(line)
        if parsed:
            out.append(parsed)
    return out


def _owning_context(path: str, contexts: list[contextmap.Context]) -> str | None:
    """Return the id of a context that owns *path* (most-specific), else None."""
    cands = contextmap.candidates_for_path(contexts, path)
    return cands[0][0].id if cands else None


# ---------------------------------------------------------------------------
# Classification (US1, FR-003)
# ---------------------------------------------------------------------------


@dataclass
class _Classification:
    paths: list[dict[str, str]]
    counts: dict[str, int]
    # basis is True when there is any signal to classify against (plan path
    # declarations, declared/recorded contexts, a resolvable map, or an
    # acknowledgement). When False, every path would be `unexplained`, which is
    # not a meaningful drift signal — the always-on review gate degrades to
    # SKIPPED so upgrading a repo whose plan predates the declaration convention
    # is not retroactively rejected (roadmap Rule 5).
    basis: bool


@dataclass
class _Ctx:
    """Classification inputs loaded once (map parsed once) and reused across
    classify / validate / ownership to avoid re-deriving state (R9)."""

    data: dict
    acks: set[str]
    planned: set[str]
    accounted: set[str]
    contexts: list[contextmap.Context] | None
    feature_name: str | None


def _load_ctx(root: Path) -> _Ctx:
    fd = _feature_dir(root)
    data = ledger.load_raw(fd) if fd is not None and (fd / "status.yaml").is_file() else {}
    plan_text = _plan_text(root)
    # "accounted" contexts = declared in the plan ∪ recorded in any task's
    # provenance. classify (ownership branch) and validate (contradictory
    # ownership) use the SAME set so the two commands never disagree — a path
    # owned by an accounted context is `planned`/no-defect; owned by an
    # unaccounted context is `unexplained`/contradictory-ownership.
    accounted = set(speckit.parse_plan_context_ids(plan_text))
    for t in data.get("tasks") or []:
        if isinstance(t, dict):
            accounted.update((t.get("context_provenance") or {}).get("context_ids") or [])
    vr = contextmap.validate(root)
    contexts = vr.contexts if vr.status in contextmap.RESOLVABLE else None
    return _Ctx(
        data=data, acks=_acknowledged_paths(data), planned=_planned_paths(plan_text),
        accounted=accounted, contexts=contexts, feature_name=fd.name if fd is not None else None,
    )


def _acknowledged_paths(data: dict) -> set[str]:
    return {
        norm_path(a["path"])
        for a in data.get("acknowledgements") or []
        if isinstance(a, dict) and isinstance(a.get("path"), str)
    }


def classify(
    root: Path, *, explicit_paths: list[str] | None = None, ctx: _Ctx | None = None
) -> _Classification | TraceResult:
    """Classify every effective-diff path (R2). Returns a usage :class:`TraceResult`
    when the change set cannot be derived from Git (fail closed, never fail open)."""
    ctx = ctx or _load_ctx(root)

    if explicit_paths is not None:
        changes = [("specified", norm_path(p)) for p in explicit_paths]
    else:
        repo = gitops.find_repo(root)
        if repo is None:
            return TraceResult(
                "trace classify", USAGE_ERROR,
                "trace classify: not a Git repository and no --path given",
            )
        baseline = resolve_baseline(root, repo)
        if baseline is None:
            return TraceResult(
                "trace classify", USAGE_ERROR,
                "trace classify: no resolvable baseline; pass --path explicitly",
            )
        changes = _name_status(repo, baseline)

    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    for change, path in sorted(changes, key=lambda t: t[1]):
        if path in seen or is_managed(path, ctx.feature_name):
            continue
        seen.add(path)
        cls, attribution = _classify_one(path, ctx)
        rows.append({"path": path, "change": change, "class": cls, "attribution": attribution})

    counts = {PLANNED: 0, DISCOVERED: 0, UNEXPLAINED: 0}
    for r in rows:
        counts[r["class"]] += 1
    basis = bool(ctx.planned or ctx.accounted or ctx.acks or ctx.contexts)
    return _Classification(paths=rows, counts=counts, basis=basis)


def _classify_one(path: str, ctx: _Ctx) -> tuple[str, str]:
    """Assign one class by the fixed precedence: discovery > planned > unexplained."""
    if path in ctx.acks:  # discovery precedence (FR-003)
        return DISCOVERED, "acknowledged"
    if path in ctx.planned:
        return PLANNED, "plan-declared"
    if ctx.contexts is not None and ctx.accounted:
        owner = _owning_context(path, ctx.contexts)
        if owner is not None and owner in ctx.accounted:
            return PLANNED, f"owned-by:{owner}"
    return UNEXPLAINED, "none"


def cmd_classify(root: Path, *, explicit_paths: list[str] | None = None) -> TraceResult:
    """`specops trace classify` — describe every effective-diff path (read-only)."""
    result = classify(root, explicit_paths=explicit_paths)
    if isinstance(result, TraceResult):
        return result
    lines = [
        f"{r['class']:<28} {r['path']}  ({r['attribution']})"
        for r in sorted(result.paths, key=lambda r: (r["class"], r["path"]))
    ]
    header = (
        f"trace classify: {result.counts[PLANNED]} planned, "
        f"{result.counts[DISCOVERED]} discovered-and-acknowledged, "
        f"{result.counts[UNEXPLAINED]} unexplained"
    )
    human = header + ("\n" + "\n".join(lines) if lines else "")
    return TraceResult(
        "trace classify", TRACE_OK, human,
        {"paths": result.paths, "counts": result.counts},
    )


# ---------------------------------------------------------------------------
# Trace graph + validation (US3, FR-009)
# ---------------------------------------------------------------------------


def _coverage(spec_text: str, tasks_text: str) -> dict[str, list[str]]:
    """Map each spec SC id → covering task ids (mirrors consistency.run)."""
    scs = set(speckit.extract_sc_ids(spec_text))
    covered: dict[str, list[str]] = {sc: [] for sc in scs}
    for line in tasks_text.splitlines():
        task_ids = speckit.extract_task_ids(line)
        tid = task_ids[0] if task_ids else None
        if tid is None:
            continue
        for tag in speckit.extract_coverage_tags(line):
            if tag in covered:
                covered[tag].append(tid)
    return covered


def _story_of_task(tasks_text: str) -> dict[str, str]:
    """Map task id → its `[USn]` story label (or '' when unlabeled)."""
    out: dict[str, str] = {}
    for line in tasks_text.splitlines():
        ids = speckit.extract_task_ids(line)
        if not ids:
            continue
        m = re.search(r"\[(US\d+)\]", line)
        out[ids[0]] = m.group(1) if m else ""
    return out


def _structured_rounds(data: dict) -> set[int]:
    """Rounds whose cycle owns a structured handoff (Feature 011)."""
    return {
        cycle.get("round") or 0
        for cycle in data.get("review_cycles") or []
        if isinstance(cycle, dict) and isinstance(cycle.get("handoff"), dict)
    }


def _structured_findings(data: dict) -> list[dict[str, Any]]:
    """Findings sourced from the v5 handoff state, carrying stable ids (Feature 011)."""
    out: list[dict[str, Any]] = []
    for cycle in data.get("review_cycles") or []:
        if not isinstance(cycle, dict):
            continue
        handoff = cycle.get("handoff")
        if not isinstance(handoff, dict):
            continue
        rnd = cycle.get("round") or 0
        for f in handoff.get("findings") or []:
            if isinstance(f, dict):
                out.append({
                    "id": f.get("id"), "file": f.get("file"), "line": f.get("line"),
                    "text": f.get("action"), "round": rnd,
                })
    return out


def _legacy_findings(feature_dir: Path, skip_rounds: set[int]) -> list[dict[str, Any]]:
    """Parse `revisions/revision-*.md` for rounds not covered by a structured handoff."""
    rev_dir = feature_dir / "revisions"
    if not rev_dir.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for rev in sorted(rev_dir.glob("revision-*.md")):
        m = re.search(r"revision-(\d+)\.md$", rev.name)
        rnd = int(m.group(1)) if m else 0
        if rnd in skip_rounds:
            continue
        for line in rev.read_text(encoding="utf-8").splitlines():
            parsed = findings.parse_finding_line(line)
            if parsed is not None:
                out.append({
                    "file": parsed["file"], "line": parsed["line"],
                    "text": parsed["action"], "round": rnd,
                })
    return out


def _findings(feature_dir: Path, data: dict | None = None) -> list[dict[str, Any]]:
    """Findings for the trace. Uses the v5 structured handoff findings (with stable
    ids) for rounds that have a handoff, and falls back to parsing
    `revisions/revision-*.md` for **rounds that do not** — so a feature that mixes
    early legacy rounds with later structured rounds reports both, and pre-feature
    ledgers still trace (FR-015)."""
    data = data or {}
    findings = _structured_findings(data) + _legacy_findings(
        feature_dir, skip_rounds=_structured_rounds(data)
    )
    return sorted(findings, key=lambda f: (
        f["round"], f.get("file") or "",
        f["line"] if isinstance(f.get("line"), int) else -1, f.get("id") or "",
    ))


def _amendment_view(
    task: dict, evidence_by_id: dict[str, dict]
) -> tuple[bool, list[str]]:
    """Is this task's *current* evidence an amendment, and what did it displace?

    Current is the single ref whose record has no ``superseded_by``; the history is
    every ref that does, oldest first (see specs/026 data-model). A task that was
    never amended yields ``(False, [])`` and contributes no keys to the report.
    """
    refs = [r for r in task.get("evidence_refs") or [] if r in evidence_by_id]
    current = [r for r in refs if evidence_by_id[r].get("superseded_by") is None]
    amended = any(evidence_by_id[r].get("amendment") for r in current)
    history = [r for r in refs if evidence_by_id[r].get("superseded_by") is not None]
    return amended, history


def build_graph(root: Path) -> dict[str, Any]:
    """Materialize the trace graph from ledger + provenance + findings (R4)."""
    fd = _feature_dir(root)
    if fd is None:
        raise SpecopsError("Cannot resolve active feature directory.")
    data = ledger.load_raw(fd) if (fd / "status.yaml").is_file() else {}
    spec_text = _read(fd / "spec.md")
    tasks_text = _read(fd / "tasks.md")

    coverage = _coverage(spec_text, tasks_text)
    tasks_by_id: dict[str, dict] = {
        t["id"]: t
        for t in data.get("tasks") or []
        if isinstance(t, dict) and isinstance(t.get("id"), str)
    }

    sc_nodes = []
    for sc in sorted(coverage):
        covering = coverage[sc]
        done = [
            tid for tid in covering
            if tasks_by_id.get(tid, {}).get("status") == "DONE"
        ]
        sc_nodes.append({
            "sc": sc,
            "tasks": sorted(covering),
            "completed": bool(covering) and len(done) == len(covering),
        })

    evidence_by_id = {
        r["id"]: r for r in data.get("evidence") or []
        if isinstance(r, dict) and isinstance(r.get("id"), str)
    }

    task_nodes = []
    for tid in sorted(tasks_by_id):
        t = tasks_by_id[tid]
        if t.get("orphaned"):
            continue
        prov = t.get("context_provenance") or {}
        node: dict[str, Any] = {
            "id": tid,
            "status": t.get("status"),
            "evidence": t.get("evidence"),
            "commits": t.get("commits") or [],
            "contexts": prov.get("context_ids") or [],
            "digest": prov.get("digest"),
        }
        # Feature 026 (FR-006): an amended close is never rendered as an original one.
        # Both keys are additive and *absent* for an ordinary close, so a consumer
        # reading a pre-026 report sees exactly what it saw before.
        amended, history = _amendment_view(t, evidence_by_id)
        if amended:
            node["evidence_amended"] = True
            node["evidence_history"] = history
        task_nodes.append(node)

    cycles = [
        {"round": c.get("round"), "result": c.get("result")}
        for c in data.get("review_cycles") or [] if isinstance(c, dict)
    ]

    return {
        "success_criteria": sc_nodes,
        "tasks": task_nodes,
        "review_cycles": cycles,
        "findings": _findings(fd, data),
        "acknowledgements": [
            {"path": a.get("path"), "task": a.get("task"), "reason": a.get("reason"),
             "out_of_feature": bool(a.get("out_of_feature"))}
            for a in data.get("acknowledgements") or [] if isinstance(a, dict)
        ],
    }


def _defect(kind: str, detail: str, ref: str) -> dict[str, str]:
    return {"kind": kind, "detail": detail, "ref": ref}


def validate_trace(root: Path, *, ctx: _Ctx | None = None) -> list[dict[str, str]]:
    """Return the trace defects (R5); [] when the trace is complete."""
    fd = _feature_dir(root)
    if fd is None:
        raise SpecopsError("Cannot resolve active feature directory.")
    ctx = ctx or _load_ctx(root)
    data = ctx.data
    spec_text = _read(fd / "spec.md")
    tasks_text = _read(fd / "tasks.md")

    coverage = _coverage(spec_text, tasks_text)
    tasks_by_id: dict[str, dict] = {
        t["id"]: t
        for t in data.get("tasks") or []
        if isinstance(t, dict) and isinstance(t.get("id"), str)
    }
    story_of = _story_of_task(tasks_text)
    defects: list[dict[str, str]] = []

    # 1. uncovered-sc
    for sc in sorted(coverage):
        if not coverage[sc]:
            defects.append(_defect("uncovered-sc", f"SC '{sc}' has no covering task", sc))

    # 2. missing-link: DONE task without evidence; user story with no commit
    for tid in sorted(tasks_by_id):
        t = tasks_by_id[tid]
        if t.get("orphaned"):
            continue
        if t.get("status") == "DONE" and not t.get("evidence"):
            defects.append(_defect("missing-link", f"task '{tid}' is DONE without evidence", tid))
    for story, tids in sorted(_group_by_story(tasks_by_id, story_of).items()):
        if not story or not tids:
            continue
        if all(tasks_by_id[t].get("status") == "DONE" for t in tids) and not any(
            tasks_by_id[t].get("commits") for t in tids
        ):
            defects.append(_defect("missing-link", f"user story '{story}' has no commit", story))

    # 3. dangling-reference: coverage/ack/commit references that do not resolve
    for sc, tids in sorted(coverage.items()):
        for tid in tids:
            if tid not in tasks_by_id:
                defects.append(
                    _defect("dangling-reference",
                            f"SC '{sc}' covering task '{tid}' not in ledger", tid)
                )
    known_tasks = {tid for tid, t in tasks_by_id.items() if not t.get("orphaned")}
    for a in data.get("acknowledgements") or []:
        # out-of-feature acknowledgements legitimately carry no task — skip them.
        if isinstance(a, dict) and not a.get("out_of_feature") \
                and a.get("task") not in known_tasks:
            defects.append(
                _defect("dangling-reference",
                        f"acknowledgement task '{a.get('task')}' not in ledger", str(a.get("task")))
            )
    repo = gitops.find_repo(root)
    if repo is not None:
        for tid in sorted(tasks_by_id):
            for sha in tasks_by_id[tid].get("commits") or []:
                if not gitops.commit_exists(repo, sha):
                    defects.append(_defect(
                        "dangling-reference",
                        f"task '{tid}' commit '{sha[:7]}' not in Git tree "
                        "(see 'specops reconcile')", sha))

    # 4. contradictory-ownership: effective-diff path owned by an unaccounted context
    defects.extend(_ownership_defects(root, ctx))
    return defects


def _group_by_story(tasks_by_id: dict, story_of: dict[str, str]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for tid, t in tasks_by_id.items():
        if t.get("orphaned"):
            continue
        groups.setdefault(story_of.get(tid, ""), []).append(tid)
    return groups


def _ownership_defects(root: Path, ctx: _Ctx) -> list[dict[str, str]]:
    # Uses the same `accounted` set as classify, so a path classify calls
    # `unexplained` for an unaccounted owner is reported here, and one it calls
    # `planned` is not — the two commands agree.
    if ctx.contexts is None:
        return []
    repo = gitops.find_repo(root)
    if repo is None:
        return []
    baseline = resolve_baseline(root, repo)
    if baseline is None:
        return []
    out: list[dict[str, str]] = []
    for _change, path in sorted(_name_status(repo, baseline), key=lambda t: t[1]):
        if is_managed(path, ctx.feature_name) or path in ctx.planned or path in ctx.acks:
            continue
        owner = _owning_context(path, ctx.contexts)
        if owner is not None and owner not in ctx.accounted:
            out.append({
                "kind": "contradictory-ownership",
                "detail": f"path '{path}' owned by undeclared/unassociated context '{owner}'",
                "ref": path,
            })
    return out


def cmd_validate(root: Path) -> TraceResult:
    """`specops trace validate` — fail closed on any defect or unexplained path.

    Loads classification inputs once (map parsed once). If the effective diff
    cannot be derived (not a repo / no baseline) the classify usage error is
    returned as-is (exit `2`) — the command fails closed, never reporting a clean
    pass for drift it never actually evaluated (Principle VI)."""
    ctx = _load_ctx(root)
    result = classify(root, ctx=ctx)
    if isinstance(result, TraceResult):
        return result  # usage error — fail closed, not a silent pass
    unexplained = [r["path"] for r in result.paths if r["class"] == UNEXPLAINED]
    defects = validate_trace(root, ctx=ctx)
    if not defects and not unexplained:
        return TraceResult("trace validate", TRACE_OK,
                           "trace validate: complete trace, no unexplained paths",
                           {"defects": [], "unexplained": []})
    lines = [f"trace: {d['kind']} - {d['detail']}" for d in defects]
    lines += [f"trace: unexplained path - {p}" for p in unexplained]
    status_val = DRIFT_BLOCKED if unexplained and not defects else TRACE_INCOMPLETE
    return TraceResult("trace validate", status_val, "\n".join(lines),
                       {"defects": defects, "unexplained": unexplained})


def cmd_report(root: Path) -> TraceResult:
    """`specops trace report` — render the full chain (read-only)."""
    graph = build_graph(root)
    lines: list[str] = []
    for sc in graph["success_criteria"]:
        mark = "complete" if sc["completed"] else "in-progress"
        lines.append(f"{sc['sc']} [{mark}]: tasks {', '.join(sc['tasks']) or '(none)'}")
    disc = graph["acknowledgements"]
    if disc:
        lines.append("Discoveries:")
        for a in sorted(disc, key=lambda a: str(a.get("path"))):
            scope = "out-of-feature" if a.get("out_of_feature") else f"task {a.get('task')}"
            lines.append(f"  {a['path']}  ({scope}: {a['reason']})")
    human = "\n".join(lines) if lines else "trace report: no success criteria"
    return TraceResult("trace report", TRACE_OK, human, {"graph": graph})


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


# ---------------------------------------------------------------------------
# Acknowledgement (US2, FR-005..FR-007)
# ---------------------------------------------------------------------------


def cmd_acknowledge(
    root: Path, path: str, *, task: str | None = None, reason: str,
    out_of_feature: bool = False,
) -> TraceResult:
    """Record a one-time path-level acknowledgement (state-changing).

    Two modes: a **task-bound** acknowledgement of a path discovered while working a
    task (``--task``), or an **out-of-feature** acknowledgement of a path that
    belongs to no task at all — tooling/methodology changes (``skills/``, ``agents/``,
    ``.claude/`` …) made to support the feature's development (``--out-of-feature``,
    no task). Both stop the path being ``unexplained`` so the drift gate passes; the
    out-of-feature record carries ``out_of_feature: true`` (and no task) so audits can
    tell tooling changes apart from in-feature discovered scope.

    Precondition failures (not-a-repo, identity mismatch, stale write) raise
    SpecopsError for the CLI error boundary; semantic outcomes return a
    :class:`TraceResult`.
    """
    reason = (reason or "").strip()
    if not path or not reason:
        return TraceResult("trace acknowledge", USAGE_ERROR,
                           "trace acknowledge: path and --reason are required")
    if out_of_feature and task:
        return TraceResult("trace acknowledge", USAGE_ERROR,
                           "trace acknowledge: --out-of-feature cannot be combined with --task")
    if not out_of_feature and not task:
        return TraceResult("trace acknowledge", USAGE_ERROR,
                           "trace acknowledge: --task is required "
                           "(or --out-of-feature for a tooling path with no task)")
    path = norm_path(path)  # store normalized so classification matches Git-reported paths
    # Mirror the record shape so the --json payload stays byte-compatible per mode:
    # a task-bound ack keeps its prior {path, task}; an out-of-feature ack omits task.
    extra: dict[str, Any] = {"path": path}
    if out_of_feature:
        extra["out_of_feature"] = True
    else:
        extra["task"] = task

    repo = gitops.find_repo(root)
    if repo is None:
        return TraceResult("trace acknowledge", USAGE_ERROR,
                           "trace acknowledge: not a Git repository")

    feature_dir = status.get_feature_dir(root)
    data, base_rev, base_violations, _repo = status.load_for_write(root, feature_dir)

    if not out_of_feature:
        known = {t.get("id") for t in data.get("tasks") or [] if not t.get("orphaned")}
        if task not in known:
            return TraceResult("trace acknowledge", ACK_UNKNOWN_TASK,
                               f"trace acknowledge: unknown task '{task}'", extra)

    # already-planned (never-discovered) path → no-op (FR-007). The check ignores
    # existing acknowledgements (acks=∅) so it reflects only plan/ownership.
    check_ctx = replace(_load_ctx(root), acks=set())
    existing = {
        norm_path(a["path"]): a for a in data.get("acknowledgements") or []
        if isinstance(a, dict) and isinstance(a.get("path"), str)
    }
    if path not in existing:
        cls, _attr = _classify_one(path, check_ctx)
        if cls == PLANNED:
            return TraceResult("trace acknowledge", ACK_ALREADY_PLANNED,
                               f"trace acknowledge: '{path}' is already planned; "
                               "no acknowledgement recorded", extra)

    prior = existing.get(path)
    if prior is not None:
        same = (
            bool(prior.get("out_of_feature")) == out_of_feature
            and (prior.get("task") or None) == (task or None)
            and (prior.get("reason") or "").strip() == reason
        )
        if same:
            return TraceResult("trace acknowledge", ACK_IDEMPOTENT,
                               f"trace acknowledge: '{path}' already acknowledged (idempotent)",
                               extra)
        return TraceResult("trace acknowledge", ACK_CONFLICT,
                           f"trace acknowledge: '{path}' already acknowledged by a "
                           "different task/reason; "
                           "existing record left unchanged", extra)

    record: records.AcknowledgementRecord = {
        "path": path, "reason": reason,
        "map_digest": contextmap.map_digest(root), "at": ledger.now_utc(),
    }
    if out_of_feature:
        record["out_of_feature"] = True
    else:
        record["task"] = task  # type: ignore[typeddict-item]
    data.setdefault("acknowledgements", []).append(record)
    status.finalize(feature_dir, data, base_rev, base_violations)
    scope = "out-of-feature" if out_of_feature else f"task {task}"
    return TraceResult("trace acknowledge", ACK_RECORDED,
                       f"trace acknowledge: recorded '{path}' ({scope})", extra)


# ---------------------------------------------------------------------------
# Commit linkage (surgical sha → task binding; issue #62)
# ---------------------------------------------------------------------------


def cmd_link(root: Path, *, task: str, commits: list[str]) -> TraceResult:
    """Bind explicit commit shas to a task's ``commits`` field (state-changing).

    The surgical companion to ``complete-task``'s range harvest: where
    ``complete-task`` sweeps ``started_commit..HEAD`` (and only while the task is
    IN_PROGRESS), this writes caller-named shas into a specific task regardless of
    its status. Union semantics — shas already present are a no-op — so the call is
    idempotent and never drops an existing binding. Each sha is resolved to its
    full form and required to be reachable from HEAD, so a link can never introduce
    the ``dangling-reference`` (``commit_exists``) or ``reconcile`` (``is_ancestor``)
    defect it exists to clear.

    Precondition failures (not-a-repo, identity mismatch, stale write) raise
    SpecopsError for the CLI error boundary; semantic outcomes return a
    :class:`TraceResult`.
    """
    shas = [c.strip() for c in (commits or []) if c and c.strip()]
    if not task or not shas:
        return TraceResult("trace link", USAGE_ERROR,
                           "trace link: --task and at least one --commit are required")

    repo = gitops.find_repo(root)
    if repo is None:
        return TraceResult("trace link", USAGE_ERROR,
                           "trace link: not a Git repository")

    feature_dir = status.get_feature_dir(root)
    data, base_rev, base_violations, _repo = status.load_for_write(root, feature_dir)

    tasks_by_id = {
        t["id"]: t for t in data.get("tasks") or []
        if isinstance(t, dict) and isinstance(t.get("id"), str)
    }
    rec = tasks_by_id.get(task)
    if rec is None or rec.get("orphaned"):
        return TraceResult("trace link", LINK_UNKNOWN_TASK,
                           f"trace link: unknown task '{task}'", {"task": task})

    resolved: list[str] = []
    for c in shas:
        full = gitops.resolve_commit(repo, c)
        if full is None or not gitops.is_ancestor(repo, full):
            return TraceResult("trace link", LINK_BAD_COMMIT,
                               f"trace link: commit '{c}' is not in branch history",
                               {"task": task, "commit": c})
        resolved.append(full)

    existing = list(rec.get("commits") or [])
    added = [s for s in dict.fromkeys(resolved) if s not in existing]
    if not added:
        return TraceResult("trace link", LINK_IDEMPOTENT,
                           f"trace link: task '{task}' already carries the supplied "
                           f"commit(s); {len(existing)} binding(s) total (idempotent)",
                           {"task": task, "commits": existing})

    # Store the union deduplicated and newest-first so the task upholds the
    # `commits[0] == HEAD-most` contract evidence-range derivation assumes,
    # regardless of the order the shas were supplied in.
    rec["commits"] = gitops.sort_commits_newest_first(repo, existing + added)
    status.finalize(feature_dir, data, base_rev, base_violations)
    return TraceResult("trace link", LINK_RECORDED,
                       f"trace link: linked {len(added)} commit(s) to task '{task}'",
                       {"task": task, "commits": rec["commits"], "added": added})
