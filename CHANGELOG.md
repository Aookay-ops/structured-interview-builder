# Changelog

All notable changes to the Structured Interview Questions Builder. Newest first.
Each entry lists the evidence that prompted the change.

## v1.0 (draft, December 2026; date set when the v1.0 tag is created)

### Usability
- **Keep questions in step 2.** A **Keep** box next to each question in step 2 approves it, and kept
  questions stay when a new set is generated. Step 3 becomes the final review, and its Decision setting
  stays in sync with the Keep box.
  *Evidence:* M3 usability test, task T2: 2 of 5 testers were unsure how to keep questions; peer reviewer 1.
- Step 2 now shows how many questions are kept and what to do next. The step 2 button reads
  "Generate new set (kept questions stay)" so it matches the Keep box.
- **Choose a role from its card.** Each role card in step 1 has a "Build questions for this role" button
  that selects the role and opens step 2. This replaces the dropdown below the cards, which left users
  scrolling back up to find the tabs. Steps 2 and 3 also have a "Continue" button at the bottom.
  *Evidence:* owner walkthrough of the deployed v1.0 build (December 10).
- **Export requires a decision on every question.** The download button stays disabled while any
  question is still in Draft, or rejected without a reason, and a message lists which questions still
  need a decision and why the download is locked.
  *Evidence:* owner walkthrough of the deployed v1.0 build (December 10); keeps the human review gate.

### Question bank (each change applied only after a human reviewer decision; see `tools/apply_review.py`)
- **Action 1, competency-sort misfits.** Proposed rewordings for PC-02, FT-02, and AP-02, each with an
  alternate. The owner accepted the main wording for all three on December 10. They stay
  `pending_review` (not shown in the app) until a re-sort with new sorters supports them.
  *Evidence:* M3 competency sort, 1 or fewer of 4 sorters matched each item; peer reviewers 1 and 2.
- **Action 2, setting-neutral wording.** Proposed rewordings for SC-01, SC-02, SC-03, SC-05, SC-06,
  RB-02, RB-04, and RB-05, which assumed an outside partner or client. The owner accepted all eight
  on December 10, and they are live. RB-01 keeps "outside your organization" as job-related for the
  Partnerships role.
  *Evidence:* M3 experience-access wording audit.
- **Action 4, question-specific anchor examples.** PC-02, FT-02, and AP-02 carry example answers at
  ratings 3 and 5, shown in step 2 and in the Word guide.
  *Evidence:* peer reviewer 1 (anchor fit); M3 validity check (b).
- `tools/apply_review.py` records each decision on the question: date, reviewer role, and previous text.

### Validation
- `validation/simulate_draws.py` runs the coverage simulation on the app's own draw code with a fixed
  seed, saves the results to `validation/results/`, and `--compare` checks a fresh run against them.
  *Evidence:* instructor feedback on M3 (verify AI-reported simulations against saved run results).

### Code and configuration
- Draw logic moved from `app.py` to `bank.py`, shared by the app and the simulation.
- Theme file moved to `.streamlit/config.toml`, where Streamlit reads it. In v0.7 it sat in the
  repository root, so the MiM theme may not have loaded.
- Added `RUNBOOK.md`, `MODEL_CARD.md`, and this changelog.

## v0.7 (November 2026)
- Added an in-app "How this tool works" panel, next-step prompts between tabs, and an 8-line notes area
  kept on the same page as each question in the Word guide.
  *Evidence:* M3 usability test and peer review.
- Returned PC-02, FT-02, and AP-02 to `pending_review` after the competency sort.

## v0.6 (November 2026)
- Added guidance that examples can come from any setting, and how to use ratings 2 and 4.
- Added the README.

## v0.5
- Question bank v3 (54 questions), Word export, set lock, review log.
