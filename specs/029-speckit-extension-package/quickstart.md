# Quickstart: validating the Spec Kit Extension Package

**Contracts**: [extension-package](./contracts/extension-package.md) · [cli](./contracts/cli.md)

Run everything in throwaway folders, never in this repository (No Self-Application). Do not
install the `hermes` integration in these checks: it writes to your home folder.

## Setup

```bash
conda run -n specops pip install -e ".[dev]"
python -m venv /tmp/speckit-floor && /tmp/speckit-floor/bin/pip install "specify-cli==0.15.1"
```

The Python in `specops` must be 3.11+ to get `specify` from the `dev` extra. Otherwise run
`uv tool install specify-cli`.

## 1. Automated suites

```bash
conda run -n specops pytest                      # everything, latest Spec Kit
PATH=/tmp/speckit-floor/bin:$PATH SPECOPS_REQUIRE_SPECKIT=1 \
  conda run -n specops pytest -m speckit --no-cov   # same checks at the floor
conda run -n specops ruff check . && conda run -n specops mypy src/specops
```

`conda run` can put its own folder first on `PATH`. The test session prints the `specify`
version in use: check that it says `0.15.1` in the second command.

Expected: all pass. The ledger, gate, finding and approval tests have no diff (SC-009).

## 2. Scenarios

Base project for each: `git init`, then
`specify init --here --force --integration claude`, `specify integration install gemini`,
and, on 1.x, `specify integration install none`.

| # | Do | Expect | Covers |
|---|---|---|---|
| 1 | `specify workflow add --dev` on each shipped workflow | exit 0 on both versions | SC-001 |
| 2 | `specops init` | `created`; Claude and Gemini listed, `none` skipped; `specify extension list` shows SpecOps enabled; integration status OK | SC-002, SC-004 |
| 3 | Check `.specify/extensions.yml` | every SpecOps hook has a `command`, and its file exists for Claude and Gemini; the Gemini files parse as TOML | SC-002 |
| 4 | `git status` after scenario 2 | only new SpecOps files; no prompt, template or script changed, including file modes | SC-014 |
| 5 | Repeat scenario 2 in a second copy with `specops extension install` | same files, except timestamps | SC-014 |
| 6 | `specify integration use gemini`, then read both review commands | Claude's says `claude` and names `/code-review`; Gemini's says `gemini` | SC-010 |
| 7 | Run `specops-lite` in a terminal and choose `abort` at the first gate | the run ends as aborted; no `lane.yaml` is created | SC-003 |
| 8 | Install SpecOps 0.14.1 in a fresh project, add an in-progress ledger and the `git` extension, then upgrade and run `specops extension migrate` | state `native` → `package`; ledger and `specops.json` identical; `git` hooks identical; no `specops-review` file or top-level `commands:`/`specops:` key left | SC-005, SC-011 |
| 9 | Make each `specify` call fail in turn during install and migrate (automated) | the project is identical to before | SC-006 |
| 10 | Seed each fault in the `doctor` contract table | each is reported with its action; the project is unchanged | SC-007 |
| 11 | Repeat 2 and 8 with `HTTPS_PROXY=http://127.0.0.1:9` | same results | SC-008 |
| 12 | `python -m specops.package /tmp/specops.zip`, serve it with `python -m http.server --bind 127.0.0.1`, then `specify extension add specops --from http://127.0.0.1:8000/specops.zip` | installs; then `specops init` completes the setup | SC-012 |
| 13 | Put a `specify` 0.12.0 first on `PATH`, then run `specops init`; repeat with no `specify` | the message in the CLI contract, exit 1, `git status` clean | SC-013 |
| 14 | Scenario 13 in a project already on the package | same refusal, without the downgrade option | SC-013 |

## 3. Manual check with an agent

In a scenario 2 project, run `/speckit-plan` in Claude Code. The agent must run
`speckit-specops-plan` before planning. Continue to `/speckit-specops-review` and check that
it invokes `/code-review`.

## 4. After release

Install the published archive from its release URL, then file the catalog form with the
content of `docs/catalog-submission.md`.
