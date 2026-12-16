## SpecOps Implementation Hand-off

This runs when `/speckit.implement` ends. It opens the review cycle.

- If the `specops` command is not available in this environment, skip this command.
- Run `specops status show`. If any task of the feature is not `DONE`, stop here: the
  implementation continues in another session, and the phase stays `IMPLEMENT`.
- When every task is `DONE`, open the review cycle:
  `specops status transition-phase REVIEW`. If the ledger is already in `REVIEW`, continue.
  If the command refuses for any other reason, stop and ask the human.
- Then hand off to the SpecOps review command (`speckit.specops.review`). Do not review the
  work yourself as part of this command.
