# SpecOps for Spec Kit

SpecOps adds an auditable execution ledger, deterministic gates and a structured review
cycle to the Spec Kit lifecycle. You keep using Spec Kit's commands: this package's
hooks make your agent follow SpecOps' rules at each stage. The only command meant for you is
the review, `/speckit.specops.review`. The `specops` command-line tool does the actual work.

## Requirements

- Spec Kit 0.15.1 or newer, with its `specify` command installed
- Git
- The `specops` command-line tool, in the same version as this package

## Finish the setup

```bash
pip install speckit-specops
specops init
```

Run this even if you installed the package with `specify extension add`: it creates
`specops.json`, registers the SpecOps workflows and makes the commands available in every
integration of the project. Until then, SpecOps does nothing.

Documentation: https://github.com/paulo2nd/specops
