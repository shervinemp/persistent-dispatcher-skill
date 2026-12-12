---
name: persistent-dispatcher
description: Keep a long-running campaign moving indefinitely by dispatched subagents when the harness has no persistent mode. Use when a task has no natural end (multi-batch porting, migrations, research sweeps, content pipelines), when work should continue immediately as each agent returns, when running several parallel work streams with one live agent each, or when the harness only wakes you on background results - not for ordinary single-shot delegation.
version: 1.0.0
---

# Persistent dispatcher

Persistent mode = a campaign that never idles. Without harness support, build it from a **dispatch loop**: a fixed set of **slots** (work streams), each holding one live agent; when an agent returns, the dispatcher hands the next baton into that slot immediately. The campaign's memory is the **ledger** on disk, not the conversation.

## Vocabulary

- **Slot** - one work stream (a repo, a question, a pipeline). At most one live agent per slot.
- **Baton** - the unit of work an agent carries: bounded, self-contained, verifiable.
- **Ledger** - durable state on disk (queue file, README, commits): the only thing that survives a context loss.
- **Dispatch** - spawn-on-return: no slot stays empty while a baton waits.

## The loop

1. **Open the ledger.** Enumerate slots and write each slot's queue of batons. Completion: every slot has a queue, an owner rule and a stop condition.
2. **Fill every slot.** Spawn one agent per slot with the whole baton in the prompt: goal, input paths, gates, and what to write back. A fresh agent has no context, so the prompt must stand alone. Completion: exactly one live agent per slot, none double-filled.
3. **On return, verify before trusting.** Read the report and check its claims against artifacts (git log, files, tests) - a claim without a record is not a result. Update the ledger: baton done, or pruned with its reason.
4. **Refill the slot.** Spawn the next baton immediately, or extend the same agent with a follow-up if the harness lets a follow-up join its run. Completion: the slot is occupied again within the same turn.
5. **While agents run, do non-overlapping work.** Never sleep or poll for a background agent: do dispatcher work (ledger updates, reviews, docs) or end the turn - the harness resumes you on the next notification.
6. **Transition phases.** When a slot's queue drains, switch it to the next phase's queue (e.g. build -> audit -> consolidation) or retire it. The loop ends only when every slot is retired - that is the campaign's definition of done.

## Design rules

- **Bounded batons.** One agent carries one batch with a checkable completion criterion, never "continue forever". Unbounded prompts produce premature completion and scope creep.
- **The baton passes through disk.** Each agent reads the ledger first and writes it back last; never rely on a previous agent's conversation.
- **Idempotent hand-off.** Two agents in one slot must be impossible: if a spawn was malformed, re-issue it; if duplicated, keep one and say so.
- **Verification is the dispatcher's job.** Agents report, the dispatcher checks evidence, and only then does the ledger advance.
- **Resource ceiling.** A dispatch loop can eat disk, API budget and review capacity: give the ledger a budget line and prune regenerable artifacts as you go.

## Reference

[DISPATCH-FAILURES.md](DISPATCH-FAILURES.md) - what breaks a dispatch loop and how to diagnose it.
