# Contract: extension package

Adopters and Spec Kit see this layout, both in `.specify/extensions/specops/` and in the
release archive, where `extension.yml` is at the top level.

```text
extension.yml
commands/speckit.specops.<name>.md     # 12 files
workflows/specops/workflow.yml
workflows/specops-lite/workflow.yml
README.md
LICENSE
```

## `extension.yml`

```yaml
schema_version: "1.0"
extension:
  id: specops
  name: "SpecOps"
  version: "<speckit-specops version>"
  description: "<under 200 characters>"
  category: process
  effect: read-write
  author: "Paulo Segundo"
  repository: https://github.com/paulo2nd/specops
  homepage: https://github.com/paulo2nd/specops
  license: MIT
requires:
  speckit_version: ">=0.15.1"
  tools:
    - {name: specops, version: ">=<same version>", required: true}
    - {name: git, required: true}
provides:
  commands:
    - {name: speckit.specops.review, file: commands/speckit.specops.review.md, description: "…"}
    # … one per command
hooks:
  before_plan: {command: speckit.specops.plan, optional: false, description: "…"}
  # … one per hook
```

## Commands and hooks

| Command | Hook | Optional |
|---|---|---|
| `speckit.specops.lite` | `before_specify` | yes |
| `speckit.specops.specify` | `after_specify` | yes |
| `speckit.specops.clarify` | `after_clarify` | no |
| `speckit.specops.checklist` | `after_checklist` | no |
| `speckit.specops.plan` | `before_plan` | no |
| `speckit.specops.tasks` | `after_tasks` | no |
| `speckit.specops.analyze` | `after_analyze` | no |
| `speckit.specops.converge-pre` | `before_converge` | no |
| `speckit.specops.converge` | `after_converge` | no |
| `speckit.specops.implement` | `before_implement` | no |
| `speckit.specops.implement-done` | `after_implement` | no |
| `speckit.specops.review` | none (workflow and user) | — |

`/speckit.taskstoissues` still gets no hook, on purpose (Feature 022).

## Command text

1. Frontmatter with `description`.
2. The setup paragraph: without `specops.json`, record nothing, say how to finish the setup,
   and let the phase continue.
3. The directive template, unchanged except for command names.

The review's Step 3a:

```markdown
Your integration is `__AGENT__`. Follow only the section below that names it, or the last
one if none does.

#### If your integration is `claude`

<native review paragraphs, as in Feature 028>

#### Any other integration

<no native review; review the diff yourself>
```

Spec Kit replaces `__AGENT__`. The template must not contain it anywhere else.

## Guarantees

- Both workflows pass `specify workflow add` at `0.15.1` and at the latest release.
- With no project configuration, building twice gives identical files.
- The archive never contains project or machine data.
