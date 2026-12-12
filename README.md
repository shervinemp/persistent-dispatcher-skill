# Persistent Dispatcher

Keep a long-running campaign moving indefinitely by dispatched subagents when the harness has no persistent mode.

A dispatch loop is a fixed set of **slots** (work streams), each holding one live agent. When an agent returns, the dispatcher verifies the result, updates the ledger, and hands the next baton into that slot immediately. The campaign's memory is the ledger on disk, not the conversation.

```
dispatcher (this session)
  ├─ slot A ── agent ──▶ returns ──▶ verify ──▶ refill
  ├─ slot B ── agent ──▶ returns ──▶ verify ──▶ refill
  └─ ledger.json ◀── every hand-off passes through disk
```

## Contents

| Path | Purpose |
|------|---------|
| `SKILL.md` | The dispatch loop, vocabulary and design rules. |
| `DISPATCH-FAILURES.md` | Failure catalog: symptom -> mechanism -> fix. |
| `templates/ledger.example.json` | Ledger shape: slots, batons, statuses, evidence. |
| `templates/baton.md` | Prompt skeleton for a self-contained baton. |
| `scripts/ledger.py` | Stdlib-only ledger CLI: validate, status, next, claim, done, prune, init. |
| `tests/test_ledger.py` | Unittest suite for the ledger invariants. |

## The ledger

The ledger is a single JSON file committed with the campaign (or kept beside it). Each slot has a queue of batons; each baton is bounded, has a checkable gate, and records its evidence when done.

Baton states: `queued` -> `in_progress` -> `done` | `pruned`.

```bash
python scripts/ledger.py init ledger.json --campaign my-campaign --slots build,audit
python scripts/ledger.py status ledger.json
python scripts/ledger.py next ledger.json            # first queued baton per slot
python scripts/ledger.py claim ledger.json build b1 --agent ses_123
python scripts/ledger.py done ledger.json build b1 --evidence "commit abc123, tests green"
python scripts/ledger.py prune ledger.json build b2 --reason "no record on any route"
```

Rule: a baton never moves to `done` without an evidence artifact. A prune without a reason is rejected by the CLI.

## One baton cycle

Slot `build`, baton `b1`:

1. `next` shows `b1` queued with its gate.
2. `claim` marks it `in_progress` with the agent id. A second claim in the same slot is rejected - one owner per slot.
3. The agent works, commits, and reports evidence (commit, test output, artifact path).
4. The dispatcher verifies the evidence against artifacts, then `done --evidence ...`.
5. If the gate cannot pass, `prune --reason ...` instead. There is no third state.
6. `next` now shows the following baton; the slot is refilled in the same turn.

## Installation

Copy the folder into your skills directory:

- OpenCode: `~/.config/opencode/skills/persistent-dispatcher/`
- Claude-style harnesses: `~/.agents/skills/persistent-dispatcher/`

## License

MIT
