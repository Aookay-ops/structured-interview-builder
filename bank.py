"""Question-bank draw logic, shared by the app (app.py) and the validation simulation
(validation/simulate_draws.py), so the simulation tests the same code the app runs.

Only questions with status "approved" are ever drawn.
"""
import random

SET_SIZE = 5


def approved(bank, comp):
    """Approved questions for one competency."""
    return [q for q in bank[comp]["questions"] if q["status"] == "approved"]


def draw(bank, comp, exclude, seen, rng=random):
    """One approved question from comp that is not in exclude.

    Prefers questions not yet seen this session; once every question has been seen,
    the competency starts a new cycle. Returns None if no question is available.
    seen maps competency -> set of question ids and is updated in place.
    """
    pool = [q for q in approved(bank, comp) if q["id"] not in exclude]
    unseen = [q for q in pool if q["id"] not in seen.get(comp, set())]
    if not unseen and pool:  # bank exhausted for this competency: start a new cycle
        seen[comp] = set(exclude)
        unseen = pool
    if not unseen:
        return None
    q = rng.choice(unseen)
    seen.setdefault(comp, set()).add(q["id"])
    return q


def fill_set(competencies, bank, kept, seen, rng=random, set_size=SET_SIZE):
    """Pick new questions to add to the kept ones.

    kept: list of (competency, question id) pairs already in the set.
    Rule 1 (coverage): every competency gets at least one question.
    Rule 2: fill the remaining slots at random from competencies that still have questions.
    Returns a list of (competency, question dict) pairs to add.
    """
    used = {qid for _, qid in kept}
    covered = {comp for comp, _ in kept}
    picks = []
    for comp in competencies:
        if comp not in covered:
            q = draw(bank, comp, used, seen, rng)
            if q:
                picks.append((comp, q))
                used.add(q["id"])
    while len(kept) + len(picks) < set_size:
        comps = [c for c in competencies if any(q["id"] not in used for q in approved(bank, c))]
        if not comps:
            break
        comp = rng.choice(comps)
        q = draw(bank, comp, used, seen, rng)
        if q is None:
            break
        picks.append((comp, q))
        used.add(q["id"])
    return picks
