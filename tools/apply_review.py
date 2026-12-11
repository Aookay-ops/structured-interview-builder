"""Apply a human reviewer's decisions to proposed question rewordings in roles.json.

The app never shows a proposal. A proposal reaches the app only when a reviewer runs this script.
Every decision is recorded on the question (reviewed date, reviewer role, previous text).

Usage (run from the repository root):
    python tools/apply_review.py status                  # list open proposals
    python tools/apply_review.py accept SC-01 SC-02      # use the proposed text
    python tools/apply_review.py accept PC-02 --alternate  # use the alternate text instead
    python tools/apply_review.py edit SC-03 "Your own wording here."
    python tools/apply_review.py decline RB-05           # keep the current text, drop the proposal
    python tools/apply_review.py approve PC-02           # approve a pending question (after re-sort)

Action 1 questions (PC-02, FT-02, AP-02) stay "pending_review" after accept or edit, because the
plan requires a re-sort before they are approved. Run "approve" once the re-sort supports them.
Other accepted or edited questions become "approved".
Add --reviewer "role" to record a reviewer other than the project owner.
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

BANK_FILE = Path(__file__).resolve().parent.parent / "roles.json"


def load():
    return json.loads(BANK_FILE.read_text(encoding="utf-8"))


def save(data):
    BANK_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def index(data):
    return {q["id"]: q for comp in data["competencies"].values() for q in comp["questions"]}


def stamp(q, decision, reviewer):
    q["reviewed"] = f"{date.today().isoformat()}: {decision} (human reviewer: {reviewer})"


def apply_text(q, new_text, decision, reviewer):
    prop = q.pop("proposed_v1_0")
    q.setdefault("history", []).append({"text": q["text"], "status": q["status"]})
    q["text"] = new_text
    q["added"] = q.get("added", "") + ", reworded v1.0"
    if prop.get("anchor_examples"):
        q["anchor_examples"] = prop["anchor_examples"]
    q["status"] = "pending_review" if prop.get("action") == 1 else "approved"
    stamp(q, decision + (" (held for re-sort)" if q["status"] == "pending_review" else ""), reviewer)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["status", "accept", "edit", "decline", "approve"])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--alternate", action="store_true", help="accept the alternate wording")
    ap.add_argument("--reviewer", default="project owner")
    args = ap.parse_args(argv)

    data = load()
    qs = index(data)

    if args.command == "status":
        open_props = [q for q in qs.values() if "proposed_v1_0" in q]
        pending = [q for q in qs.values() if q["status"] == "pending_review"]
        print(f"Open proposals: {len(open_props)}")
        for q in open_props:
            print(f"  {q['id']} (action {q['proposed_v1_0']['action']}): {q['proposed_v1_0']['text']}")
        print(f"Pending review (not shown in app): {', '.join(q['id'] for q in pending) or 'none'}")
        return 0

    if args.command == "edit":
        if len(args.ids) != 2:
            ap.error('edit takes one id and the new text in quotes: edit SC-03 "New text."')
        targets = [(args.ids[0], args.ids[1])]
    else:
        if not args.ids:
            ap.error(f"{args.command} needs at least one question id")
        targets = [(i, None) for i in args.ids]

    for qid, text in targets:
        q = qs.get(qid)
        if q is None:
            print(f"{qid}: not found", file=sys.stderr)
            return 1
        if args.command == "approve":
            if q["status"] != "pending_review":
                print(f"{qid}: already {q['status']}, skipped")
                continue
            q["status"] = "approved"
            stamp(q, "approved after re-sort", args.reviewer)
        elif "proposed_v1_0" not in q:
            print(f"{qid}: no open proposal, skipped")
            continue
        elif args.command == "decline":
            q.pop("proposed_v1_0")
            stamp(q, "v1.0 proposal declined, current text kept", args.reviewer)
        elif args.command == "accept":
            prop = q["proposed_v1_0"]
            if args.alternate and "alternate" not in prop:
                print(f"{qid}: no alternate wording, skipped")
                continue
            apply_text(q, prop["alternate"] if args.alternate else prop["text"],
                       "v1.0 " + ("alternate " if args.alternate else "") + "rewording accepted", args.reviewer)
        elif args.command == "edit":
            apply_text(q, text, "v1.0 rewording edited by reviewer", args.reviewer)
        print(f"{qid}: {q['status']} - {q['text']}")

    save(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
