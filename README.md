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

## Installation

Copy the folder into your skills directory:

- OpenCode: `~/.config/opencode/skills/persistent-dispatcher/`
- Claude-style harnesses: `~/.agents/skills/persistent-dispatcher/`

## License

MIT
