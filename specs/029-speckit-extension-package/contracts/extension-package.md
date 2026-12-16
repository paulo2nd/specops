# Contract: extension package

Adopters and Spec Kit see this layout, both in `.specify/extensions/specops/` and in the
release archive, where `extension.yml` is at the top level.

```text
extension.yml
commands/speckit.specops.review.md
commands/speckit.specops.step.md       # internal, used by every hook
steps/<hook point>.md                  # 11 files, the rules the agent reads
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
  before_plan: {command: speckit.specops.step, optional: false, description: "…"}
  # … one per hook
```

## Hooks and rules

Every hook is mandatory and names `speckit.specops.step`. The command tells the agent to read
the file of the hook point that invoked it.

| Hook and file in `steps/` | Directive template |
|---|---|
| `before_specify` | `lite.md` |
| `after_specify` | `specify.md` |
| `after_clarify` | `clarify.md` |
| `after_checklist` | `checklist.md` |
| `before_plan` | `plan.md` |
| `after_tasks` | `tasks.md` |
| `after_analyze` | `analyze.md` |
| `before_converge` | `converge-pre.md` |
| `after_converge` | `converge.md` |
| `before_implement` | `implement.md` |
| `after_implement` | `implement-done.md` |

`/speckit.taskstoissues` still gets no hook, on purpose (Feature 022).

## Command text

1. Frontmatter with `description`.
2. The setup paragraph: without `specops.json`, record nothing, say how to finish the setup,
   and let the phase continue.
3. The body: `step.md`, or the review template.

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
