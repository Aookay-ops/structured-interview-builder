"""Coverage simulation for the question draw, using the app's own draw code (bank.py).

For each role, generates N fresh question sets (a new session each time) and checks that every set:
  1. has exactly 5 questions,
  2. has no repeated question,
  3. covers every competency for the role,
  4. uses only questions with status "approved".

Run from the repository root:
    python validation/simulate_draws.py                  # run, print summary, save results
    python validation/simulate_draws.py --compare        # run again and compare with the saved results

Saved results (same seed = same draws, on the same bank):
    validation/results/draws_seed<SEED>.csv    one row per simulated set
    validation/results/summary_seed<SEED>.json  counts and pass/fail per role, plus a fingerprint of the bank

If roles.json changes (for example after a review), the saved results no longer apply: run again
without --compare to save new results, then have a second person (or a second machine) run --compare.
"""
import argparse
import csv
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import bank as qbank  # noqa: E402

RESULTS = ROOT / "validation" / "results"


def bank_fingerprint(data):
    """Hash of each question's id, status, and text, so a comparison can tell whether the bank changed."""
    rows = sorted((q["id"], q["status"], q["text"]) for c in data["competencies"].values() for q in c["questions"])
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()[:16]


def run(data, n, seed):
    rng = random.Random(seed)
    bank = data["competencies"]
    rows, summary = [], {}
    for role in data["roles"]:
        comps = role["competencies"]
        approved_ids = {q["id"] for c in comps for q in qbank.approved(bank, c)}
        fails = Counter()
        use = Counter()
        for i in range(1, n + 1):
            picks = qbank.fill_set(comps, bank, [], {}, rng)
            ids = [q["id"] for _, q in picks]
            use.update(ids)
            ok_size = len(ids) == qbank.SET_SIZE
            ok_unique = len(set(ids)) == len(ids)
            ok_cover = {c for c, _ in picks} == set(comps)
            ok_approved = set(ids) <= approved_ids
            for name, ok in [("size", ok_size), ("unique", ok_unique), ("coverage", ok_cover),
                             ("approved_only", ok_approved)]:
                if not ok:
                    fails[name] += 1
            rows.append({"role": role["id"], "set": i, "question_ids": " ".join(ids),
                         "pass": int(ok_size and ok_unique and ok_cover and ok_approved)})
        summary[role["id"]] = {
            "sets": n,
            "sets_passing_all_checks": sum(r["pass"] for r in rows if r["role"] == role["id"]),
            "failures_by_check": dict(fails),
            "approved_questions_available": len(approved_ids),
            "questions_drawn_at_least_once": len(use),
            "least_drawn": min(use.values()) if use else 0,
            "most_drawn": max(use.values()) if use else 0,
        }
    return rows, summary


def main(argv=None):
    ap = argparse.ArgumentParser(description="Question-draw coverage simulation")
    ap.add_argument("--n", type=int, default=1000, help="sets per role (default 1000)")
    ap.add_argument("--seed", type=int, default=563)
    ap.add_argument("--compare", action="store_true", help="compare a fresh run with the saved results")
    args = ap.parse_args(argv)

    data = json.loads((ROOT / "roles.json").read_text(encoding="utf-8"))
    rows, summary = run(data, args.n, args.seed)
    meta = {"seed": args.seed, "sets_per_role": args.n, "python": sys.version.split()[0],
            "bank_fingerprint": bank_fingerprint(data)}
    csv_path = RESULTS / f"draws_seed{args.seed}.csv"
    sum_path = RESULTS / f"summary_seed{args.seed}.json"

    total = sum(s["sets"] for s in summary.values())
    passing = sum(s["sets_passing_all_checks"] for s in summary.values())
    print(f"Bank fingerprint {meta['bank_fingerprint']}, seed {args.seed}: "
          f"{passing} of {total} sets passed all four checks.")
    for rid, s in summary.items():
        print(f"  {rid}: {s['sets_passing_all_checks']}/{s['sets']} passed; failures {s['failures_by_check'] or 'none'}; "
              f"{s['questions_drawn_at_least_once']} of {s['approved_questions_available']} approved questions drawn")

    if args.compare:
        if not csv_path.exists() or not sum_path.exists():
            print("No saved results to compare. Run without --compare first.")
            return 1
        saved = json.loads(sum_path.read_text())
        if saved["meta"]["bank_fingerprint"] != meta["bank_fingerprint"]:
            print("DIFFERENT BANK: roles.json changed since the saved run, so draws are not comparable.")
            return 1
        with csv_path.open(newline="") as f:
            saved_rows = list(csv.DictReader(f))
        diffs = [(a, b) for a, b in zip(saved_rows, rows)
                 if a["role"] != b["role"] or a["question_ids"] != b["question_ids"] or int(a["pass"]) != b["pass"]]
        diffs += [None] * abs(len(saved_rows) - len(rows))
        same_summary = saved["summary"] == summary
        print(f"Compared with saved run (Python {saved['meta']['python']} vs {meta['python']}): "
              f"{len(rows) - len(diffs)} of {len(rows)} sets identical; summary "
              f"{'matches' if same_summary else 'DIFFERS'}.")
        for a, b in [d for d in diffs if d][:10]:
            print(f"  {a['role']} set {a['set']}: saved [{a['question_ids']}] vs now [{b['question_ids']}]")
        return 0 if not diffs and same_summary else 2

    RESULTS.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["role", "set", "question_ids", "pass"])
        w.writeheader()
        w.writerows(rows)
    sum_path.write_text(json.dumps({"meta": meta, "summary": summary}, indent=2) + "\n")
    print(f"Saved {csv_path.relative_to(ROOT)} and {sum_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
