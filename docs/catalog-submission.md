# Submitting SpecOps to Spec Kit's community catalog

Spec Kit's community catalog makes extensions searchable (`specify extension search`). It is
discovery only: users install from the release URL or, better, with `specops init`, and
update with `specops extension update`. None of these need the catalog entry.

SpecOps has been listed since 2026-12-16, starting with 0.15.1
([submission](https://github.com/github/spec-kit/issues/5870)). The entry does not follow our
releases: until a new version is submitted, the catalog keeps showing the previous one.

## What the repository must contain

The catalog's automated validation looks for an `extension.yml` in the repository.
[`extension/extension.yml`](../extension/extension.yml) is that file: a copy of the manifest
inside the archive. A test fails when it is out of date. After changing the version or the
commands, reinstall the project (`pip install -e .`) and run:

```bash
python -m specops.package extension/extension.yml
```

That folder is not installable by itself. The commands are built into the release archive.

## When to submit

After each SpecOps release is published, because the form needs the archive's URL. The
release workflow attaches `specops-extension-<version>.zip` to the GitHub release and prints
its SHA-256.

1. Install the published archive in a throwaway project, and finish the setup:

   ```bash
   specify extension add specops --from https://github.com/paulo2nd/specops/releases/download/v0.15.1/specops-extension-0.15.1.zip
   specops init
   ```

2. Open the [Extension Submission form](https://github.com/github/spec-kit/issues/new?template=extension_submission.yml)
   and fill it in with the content below, changing the version and the URL. Updates use the
   same form: Spec Kit's automation finds the existing entry by its ID, replaces it and keeps
   its `created_at`.
3. Spec Kit's maintainers decide whether and when to accept it.

## Form content

| Field | Value |
|---|---|
| Extension ID | `specops` |
| Extension Name | SpecOps |
| Version | `0.15.1` |
| Description | Auditable execution ledger, deterministic gates and a structured review cycle for the Spec Kit lifecycle. |
| Author | Paulo Segundo |
| Repository URL | https://github.com/paulo2nd/specops |
| Download URL | https://github.com/paulo2nd/specops/releases/download/v0.15.1/specops-extension-0.15.1.zip |
| License | MIT |
| Homepage | https://github.com/paulo2nd/specops |
| Documentation URL | https://github.com/paulo2nd/specops/blob/main/docs/commands.md |
| Changelog URL | https://github.com/paulo2nd/specops/blob/main/CHANGELOG.md |
| Required Spec Kit Version | `>=0.15.1` |
| Required Tools | `specops` (>=0.15.1) - required, `pip install speckit-specops` or `conda install -c conda-forge speckit-specops`; `git` - required |
| Number of Commands | 2 |
| Number of Hooks | 11 |
| Tags | workflow, governance, review, traceability |

**Key Features**

- Records every task, commit and piece of evidence in a ledger checked against Git
- Runs deterministic gates before any review reads code
- Keeps review findings structured, and blocks approval while a blocking one is open
- Adds a full workflow and a lightweight one built only from Spec Kit's own steps

**Testing Checklist and Submission Requirements**: check each item only after doing step 1
with the published archive.

**Testing Details**

```text
Automated tests on every change: Linux and Windows with the latest Spec Kit, and Linux with
the 0.15.1 minimum. They cover installation, the command files of Claude Code (skills) and
Gemini (TOML), integration switching, update, disable, enable, removal and this archive.
Add the results of step 1 here.
```

**Example Usage**

```bash
specify extension add specops --from https://github.com/paulo2nd/specops/releases/download/v0.15.1/specops-extension-0.15.1.zip
pip install speckit-specops
specops init

# In your agent, after /speckit.implement:
/speckit.specops.review
```

**Proposed Catalog Entry**

```json
{
  "specops": {
    "name": "SpecOps",
    "id": "specops",
    "description": "Auditable execution ledger, deterministic gates and a structured review cycle for the Spec Kit lifecycle.",
    "author": "Paulo Segundo",
    "version": "0.15.1",
    "download_url": "https://github.com/paulo2nd/specops/releases/download/v0.15.1/specops-extension-0.15.1.zip",
    "sha256": "<printed by the release workflow>",
    "repository": "https://github.com/paulo2nd/specops",
    "homepage": "https://github.com/paulo2nd/specops",
    "documentation": "https://github.com/paulo2nd/specops/blob/main/docs/commands.md",
    "changelog": "https://github.com/paulo2nd/specops/blob/main/CHANGELOG.md",
    "license": "MIT",
    "category": "process",
    "effect": "read-write",
    "requires": {
      "speckit_version": ">=0.15.1",
      "tools": [
        {"name": "specops", "version": ">=0.15.1", "required": true},
        {"name": "git", "required": true}
      ]
    },
    "provides": {"commands": 2, "hooks": 11},
    "tags": ["workflow", "governance", "review", "traceability"],
    "verified": false,
    "downloads": 0,
    "stars": 0,
    "created_at": "2026-12-16T00:00:00Z",
    "updated_at": "<submission date>"
  }
}
```
