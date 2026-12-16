## SpecOps step (internal)

A Spec Kit hook invoked this command. It adds SpecOps' rules to the Spec Kit command you are
running, and it is never a command for the user to call.

1. **Find the hook point**: the key in `.specify/extensions.yml` under which you found this
   hook. It is `before_<command>` when the Spec Kit command is about to start, and
   `after_<command>` when it has just finished. For example, `before_plan` while starting
   `/speckit.plan`.
2. **Read the file of that hook point, and only that one**:
   `.specify/extensions/specops/steps/<hook point>.md`. The files are:
{{steps}}
   If it does not exist, tell the user to run `specops extension update`, and stop and ask
   before continuing.
3. **Follow it yourself.** Never ask the user to run a SpecOps command. Rules from a `before_`
   file stay in force until the Spec Kit command ends.
4. **Return to the Spec Kit command** and continue where you were. Do not do its work here.

If no hook brought you here because the user typed this command, do nothing. Tell them that
it runs by itself, and that they only need Spec Kit's own commands, such as `/speckit.plan`.
