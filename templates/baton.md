# Baton: <id> - <short goal>

You are one agent in a dispatch loop. You own exactly one baton; do not start work outside it.

## Read first

- Ledger: `<path/to/ledger.json>` (slot `<slot>`, baton `<id>`)
- Context files: `<paths>`
- Base commit: `<sha>` (head: `<sha>`)

## Goal

<One bounded outcome, stated as a result, not an activity.>

## Gate (checkable completion)

- <command or check that must pass>
- <artifact that must exist>

## Rules

- Work only inside `<worktree/path>`; leave other sessions' uncommitted files untouched.
- Commit your work; do not rewrite shared history.
- If the gate cannot pass, stop and report why - do not widen scope.

## Write back

1. Update the ledger: mark the baton `done` with evidence, or `pruned` with a reason.
2. Report: status, evidence (commit, test output, paths), and anything the next baton must know.
