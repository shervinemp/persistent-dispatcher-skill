#!/usr/bin/env python3
"""Minimal ledger CLI for the persistent-dispatcher pattern (stdlib only).

The ledger is the campaign's memory. This tool enforces the invariants the
skill relies on: at most one live agent per slot, evidence on done, reason on
prune, and no baton silently disappearing.

Usage:
  python ledger.py init   ledger.json --campaign NAME --slots build,audit
  python ledger.py add    ledger.json build --goal "..." --gate "..."
  python ledger.py status ledger.json
  python ledger.py next   ledger.json [--slot build]
  python ledger.py claim  ledger.json build b1 [--agent ses_123]
  python ledger.py done   ledger.json build b1 --evidence "commit abc, tests green"
  python ledger.py prune  ledger.json build b2 --reason "no record on any route"
  python ledger.py validate ledger.json
"""

import argparse
import json
import sys
from datetime import datetime, timezone

STATUSES = ("queued", "in_progress", "done", "pruned")


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        fail(f"ledger not found: {path}")
    except json.JSONDecodeError as exc:
        fail(f"invalid JSON in {path}: {exc}")


def save(path, ledger):
    ledger["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(ledger, f, indent=2)
        f.write("\n")


def get_slot(ledger, slot_id):
    for slot in ledger.get("slots", []):
        if slot.get("id") == slot_id:
            return slot
    fail(f"unknown slot: {slot_id}")


def get_baton(slot, baton_id):
    for baton in slot.get("batons", []):
        if baton.get("id") == baton_id:
            return baton
    fail(f"unknown baton: {baton_id} in slot {slot['id']}")


def validate_ledger(ledger):
    errors = []
    if not isinstance(ledger.get("slots"), list):
        return ["missing 'slots' list"]
    seen = set()
    for slot in ledger["slots"]:
        sid = slot.get("id")
        if not sid:
            errors.append("slot without id")
            continue
        if sid in seen:
            errors.append(f"duplicate slot id: {sid}")
        seen.add(sid)
        live = 0
        baton_ids = set()
        for baton in slot.get("batons", []):
            bid = baton.get("id")
            if not bid:
                errors.append(f"slot {sid}: baton without id")
                continue
            if bid in baton_ids:
                errors.append(f"slot {sid}: duplicate baton id {bid}")
            baton_ids.add(bid)
            status = baton.get("status")
            if status not in STATUSES:
                errors.append(f"slot {sid} baton {bid}: bad status {status!r}")
            elif status == "in_progress":
                live += 1
            elif status == "done" and not baton.get("evidence"):
                errors.append(f"slot {sid} baton {bid}: done without evidence")
            elif status == "pruned" and not baton.get("reason"):
                errors.append(f"slot {sid} baton {bid}: pruned without reason")
        if live > 1:
            errors.append(f"slot {sid}: {live} live agents (max 1)")
    return errors


def require_valid(ledger, path):
    errors = validate_ledger(ledger)
    if errors:
        for error in errors:
            print(f"invalid: {error}", file=sys.stderr)
        fail(f"ledger is invalid: {path}")


def cmd_init(args):
    slots = [s.strip() for s in args.slots.split(",") if s.strip()]
    if not slots:
        fail("--slots must name at least one slot")
    ledger = {
        "campaign": args.campaign,
        "updated": None,
        "budget": {"maxSlots": len(slots), "note": "Slots are work streams, not agents."},
        "slots": [
            {"id": s, "owner": None, "phase": "default", "stop": "every baton done or pruned", "batons": []}
            for s in slots
        ],
    }
    save(args.ledger, ledger)
    print(f"created {args.ledger} with slots: {', '.join(slots)}")


def cmd_add(args):
    ledger = load(args.ledger)
    slot = get_slot(ledger, args.slot)
    existing = {b.get("id") for b in slot["batons"]}
    number = 1
    while f"b{number}" in existing:
        number += 1
    baton = {
        "id": f"b{number}",
        "goal": args.goal,
        "gate": args.gate,
        "status": "queued",
        "agent": None,
        "evidence": None,
        "reason": None,
    }
    slot["batons"].append(baton)
    save(args.ledger, ledger)
    print(f"added {baton['id']} to slot {slot['id']}: {baton['goal']}")


def cmd_status(args):
    ledger = load(args.ledger)
    print(f"campaign: {ledger.get('campaign', '?')}  updated: {ledger.get('updated', '?')}")
    header = f"{'slot':16} {'phase':10} {'live':4} {'queued':6} {'done':5} {'pruned':6} next"
    print(header)
    print("-" * len(header))
    for slot in ledger.get("slots", []):
        batons = slot.get("batons", [])
        count = {s: 0 for s in STATUSES}
        for baton in batons:
            count[baton.get("status", "queued")] = count.get(baton.get("status", "queued"), 0) + 1
        nxt = next((b for b in batons if b.get("status") == "queued"), None)
        label = f"{nxt['id']}: {nxt['goal']}" if nxt else "-"
        print(
            f"{slot.get('id', '?'):16} {slot.get('phase', '-'):10} {count['in_progress']:<4} "
            f"{count['queued']:<6} {count['done']:<5} {count['pruned']:<6} {label}"
        )


def cmd_next(args):
    ledger = load(args.ledger)
    slots = [get_slot(ledger, args.slot)] if args.slot else ledger.get("slots", [])
    found = False
    for slot in slots:
        baton = next((b for b in slot.get("batons", []) if b.get("status") == "queued"), None)
        if baton:
            found = True
            print(f"[{slot['id']}] {baton['id']}: {baton['goal']}")
            print(f"    gate: {baton.get('gate', '-')}")
    if not found:
        print("no queued batons")


def cmd_claim(args):
    ledger = load(args.ledger)
    slot = get_slot(ledger, args.slot)
    baton = get_baton(slot, args.baton)
    if baton.get("status") != "queued":
        fail(f"{args.baton} is {baton.get('status')}, not queued")
    live = sum(1 for b in slot["batons"] if b.get("status") == "in_progress")
    if live:
        fail(f"slot {slot['id']} already has a live agent; one owner per slot")
    baton["status"] = "in_progress"
    baton["agent"] = args.agent
    save(args.ledger, ledger)
    print(f"claimed {slot['id']}/{baton['id']} for {args.agent or 'this session'}")


def cmd_done(args):
    ledger = load(args.ledger)
    slot = get_slot(ledger, args.slot)
    baton = get_baton(slot, args.baton)
    if not args.evidence.strip():
        fail("done requires --evidence (a commit, test output, artifact path)")
    baton["status"] = "done"
    baton["evidence"] = args.evidence
    baton["agent"] = None
    save(args.ledger, ledger)
    print(f"done: {slot['id']}/{baton['id']}")


def cmd_prune(args):
    ledger = load(args.ledger)
    slot = get_slot(ledger, args.slot)
    baton = get_baton(slot, args.baton)
    if not args.reason.strip():
        fail("prune requires --reason")
    baton["status"] = "pruned"
    baton["reason"] = args.reason
    baton["agent"] = None
    save(args.ledger, ledger)
    print(f"pruned: {slot['id']}/{baton['id']}")


def cmd_validate(args):
    ledger = load(args.ledger)
    errors = validate_ledger(ledger)
    if errors:
        for error in errors:
            print(f"invalid: {error}")
        sys.exit(1)
    print(f"ok: {args.ledger}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Persistent dispatcher ledger CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="create an empty ledger")
    p.add_argument("ledger")
    p.add_argument("--campaign", required=True)
    p.add_argument("--slots", required=True, help="comma-separated slot ids")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("add", help="append a baton to a slot")
    p.add_argument("ledger")
    p.add_argument("slot")
    p.add_argument("--goal", required=True)
    p.add_argument("--gate", default="")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("status", help="print the ledger table")
    p.add_argument("ledger")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("next", help="print the next queued baton per slot")
    p.add_argument("ledger")
    p.add_argument("--slot")
    p.set_defaults(func=cmd_next)

    p = sub.add_parser("claim", help="mark a baton in progress")
    p.add_argument("ledger")
    p.add_argument("slot")
    p.add_argument("baton")
    p.add_argument("--agent", default=None)
    p.set_defaults(func=cmd_claim)

    p = sub.add_parser("done", help="complete a baton with evidence")
    p.add_argument("ledger")
    p.add_argument("slot")
    p.add_argument("baton")
    p.add_argument("--evidence", required=True)
    p.set_defaults(func=cmd_done)

    p = sub.add_parser("prune", help="retire a baton with a reason")
    p.add_argument("ledger")
    p.add_argument("slot")
    p.add_argument("baton")
    p.add_argument("--reason", required=True)
    p.set_defaults(func=cmd_prune)

    p = sub.add_parser("validate", help="check ledger invariants")
    p.add_argument("ledger")
    p.set_defaults(func=cmd_validate)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
