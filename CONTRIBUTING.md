# Contributing to SpecOps

Thanks for your interest in SpecOps. This project is at `0.x` — the CLI surface,
ledger format, and agent directives may still change. Contributions are
welcome; please read the workflow below before opening a pull request.

## Development setup

Prerequisites: Python ≥ 3.10, Git ≥ 2.30.

```bash
pip install -e ".[dev]"   # install project + dev tools in editable mode
```

Tests marked `speckit` run the real `specify` command and are skipped without it. The `dev`
extra installs it on Python 3.11 or newer; on 3.10, run `uv tool install specify-cli`.

## Quality gates

Run the same checks CI runs before pushing:

```bash
ruff check .              # lint
mypy src/specops          # type check (strict: untyped defs disallowed)
pytest                    # tests + coverage (≥ 85% required)
```

Optionally, install the [pre-commit](https://pre-commit.com) hook so the lint
gate runs automatically on every commit:

```bash
pip install pre-commit && pre-commit install
```

CI runs on pull requests (and pushes to `main`) across Python 3.10–3.14 on
Ubuntu plus a Windows leg, and also builds and smoke-tests the wheel. A pull
request must pass every check.

## Project principles

SpecOps is governed by its constitution (`.specify/memory/constitution.md`).
Two principles matter most for contributors:

- **Speckit extension, never replacement.** SpecOps is a Spec Kit extension package,
  installed through `specify extension` and `specify workflow`. Never fork or change
  Speckit's files, and never write its registries directly. SpecOps acts inside
  Speckit's commands: the review is the only command meant for people.
- **Repo-as-state.** In client repositories, all feature state lives in
  `status.yaml` and is written only through `specops` commands. Note that
  SpecOps is **not** self-applied in this repository (constitution v1.3.0):
  development here uses plain Speckit artifacts, and specops behavior is
  validated through the test-suite fixtures only.

## Language policy

All operational output (CLI messages, packaged assets, agent directives) is in
English. SpecOps parses only structural tokens (`SC-\d+`, `T\d+`, action
suffixes) — never client prose — so `spec.md`, `plan.md`, and task descriptions
may be authored in any language.

## Pull requests

1. Branch from `main`.
2. Keep changes focused; add or update tests for any behavior change.
3. Update `CHANGELOG.md` under `## [Unreleased]`.
4. Ensure all three quality gates pass locally.
5. Describe the change and its rationale in the PR body.

## Releasing (maintainers)

Version bumps ship inside the release PR:

1. In the PR: bump `version` in `pyproject.toml` and convert the
   `## [Unreleased]` section of `CHANGELOG.md` into `## [X.Y.Z] - date`
   (updating the compare links at the bottom). Reinstall the project and refresh the
   extension manifest: `python -m specops.package extension/extension.yml`. Update the
   version in `docs/catalog-submission.md`.
2. Merge the PR into `main`.
3. Create a GitHub release with tag `vX.Y.Z` (notes from the changelog).
4. Publishing to PyPI is automatic: `.github/workflows/release.yml` builds
   the sdist/wheel and uploads via PyPI Trusted Publishing when the release
   is published — no token or manual `twine` step. It then attaches the extension
   archive to the release.
5. The conda-forge bot opens a pull request in the
   [feedstock](https://github.com/conda-forge/speckit-specops-feedstock) within hours;
   review and merge it.
6. Submit the new version to Spec Kit's catalog: see `docs/catalog-submission.md`.
