# Dispatch failures

Each entry: the symptom, the mechanism, the fix.

## Duplicate agents

**Symptom:** two agents working the same slot, conflicting commits, a worktree edited from both sides.
**Mechanism:** a spawn was issued while the slot was still occupied - often because a malformed call looked like it had not run, or a return was misread.
**Fix:** one owner per slot, tracked in the ledger. Re-check the slot's state before every spawn. If duplicated, keep one, stop the other, and record which.

## Empty slot

**Symptom:** the campaign idles - no agent running while batons wait.
**Mechanism:** the dispatcher ended a turn after a return without refilling, or a spawn silently failed (malformed call, wrong tool name).
**Fix:** treat a return as a trigger: verify, update, refill in the same turn. If a spawn produces no session id, it did not run - re-issue it. Never assume.

## Fabricated dispatch state

**Symptom:** the ledger or a summary claims a result that no artifact backs.
**Mechanism:** the dispatcher (or an agent) wrote ahead of reality: pre-written results, invented tool output, "done" before the gate ran.
**Fix:** every ledger line cites its evidence artifact. Anything unbacked is deleted and re-run. A dispatch loop is only as honest as its ledger.

## Amnesia at the hand-off

**Symptom:** the next agent redoes work, ignores decisions, or contradicts earlier batches.
**Mechanism:** the baton was passed through conversation memory instead of disk; fresh agents start blank and the conversation may have been checkpointed or forked away.
**Fix:** the ledger carries decisions and their reasons, not just status. Each prompt includes the paths to read first. Assume nothing from a previous session survives.

## Collision in shared workspaces

**Symptom:** `git status` shows someone else's half-finished edits; builds break mid-batch.
**Mechanism:** parallel agents share one checkout.
**Fix:** isolated worktrees per agent, rebase onto the tip before pushing, and leave other sessions' uncommitted files untouched. Merge by rebase, verify again after it.

## Polling

**Symptom:** turns spent sleeping, re-reading the same output file, "still running" messages with no new work.
**Mechanism:** treating a background agent as interactive.
**Fix:** do non-overlapping work, or end the turn and let the notification resume you. Polling burns the same budget the dispatch loop is meant to use.

## Runaway loop

**Symptom:** agents keep spawning after the work is worthless - re-attempting documented dead ends, or a phase that never drains.
**Mechanism:** no stop condition; the queue is refilled mechanically instead of from evidence.
**Fix:** every slot needs a definition of done and a prune list with reasons. Exhaustion is a valid end state: report it and retire the slot, or transition it to a different phase explicitly.

## Stale instructions

**Symptom:** an agent follows yesterday's plan - ports a rejected entry, edits a file that moved, targets an old commit.
**Mechanism:** the baton was written before the world changed and nobody refreshed it.
**Fix:** the dispatcher re-reads the current state and rewrites the baton at spawn time; the base commit, head commit and exclusion list live in the prompt, not in a template.

## Unverified claims

**Symptom:** the campaign's speed/exactness numbers drift from reality after a few hand-offs.
**Mechanism:** each agent trusts the previous agent's claims instead of re-measuring against the current build.
**Fix:** anchors are re-baselined per build; every claim cites a fresh record or measurement; old values are stale by default.
