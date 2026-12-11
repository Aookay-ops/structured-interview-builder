# Model card: Structured interview question bank

The app does not run an AI model, and it generates no content when someone uses it. AI was used
**offline** to draft interview questions, rewordings, and anchor examples, which enter the bank only
after human review. This card documents that AI-assisted bank, following the structure of Mitchell et
al. (2019), so that users know where the content came from and what it has been tested for.

## Details

| Item | Value |
|---|---|
| Artifact | `roles.json` question bank: 9 competencies, 54 questions (6 per competency), anchors at ratings 1, 3, and 5 |
| Versions | v2: 18 questions written by the project owner. v3: 36 AI-drafted questions, approved 2026-11-14. v1.0: AI-drafted rewordings of 11 questions and anchor examples for 3, applied only by reviewer decision |
| AI system used for drafting | Claude (Anthropic), Claude Opus 5.5, November–December 2026 |
| Human review | Project owner (single reviewer, so far); every decision is recorded on the question |
| Data | Synthetic. The roles belong to Minds in Motion (MiM), a fictional nonprofit. No applicant or employee data were used. |

## Intended use

- Draft a structured, behavioral interview guide for one opening: the same questions in the same order
  for every candidate, rated against the same anchors.
- Course demonstration and teaching about structured interviews.

## Out of scope

- Scoring, ranking, or screening candidates. The app never collects candidate information.
- Any hiring decision without review by HR or an I-O professional.
- Roles outside the three synthetic MiM roles, or questions generated from free-text job descriptions.

## Factors that may affect performance

- **Candidate background.** Questions that assume a particular work setting can disadvantage career
  changers, first-time applicants, and people whose experience comes from school, caregiving, or
  volunteering. v1.0 proposes setting-neutral wording, and the guide tells interviewers to rate the
  behavior, not where it happened.
- **Reading level and language.** Questions are in English. M3 reading level averaged Flesch-Kincaid grade 5.1 (range 2.0–10.1).
- **Interviewer use.** Rating consistency depends on interviewers using the anchors; inter-rater
  agreement has not been tested.

## Metrics and evaluation

| Check | Method | Result |
|---|---|---|
| Coverage | `validation/simulate_draws.py`, 1,000 sets per role, seed 563 | 3,000 of 3,000 sets passed all four checks on the pre-review bank. A second, independent run has not yet been recorded |
| Competency fit | Card sort: 4 sorters matched 12 questions to 6 definitions (M3) | 31 of 48 (65%) matched the intended competency. Re-sort of reworded items: *to be added* |
| Wording audit | Screen of all 54 questions for protected-characteristic terms and setting assumptions (M3) | No protected-characteristic terms. 7 questions assumed an outside partner or client (M3 count; see the v1.0 review guide) |
| Usability | 5 volunteers, 3 tasks (M3) | 5 of 5 completed all tasks. Timed v1.0 re-test: *to be added* |

## Ethical considerations

- **Adverse impact cannot be measured here.** The app holds no applicant data. Risk is reduced by
  design (job-related, setting-neutral questions; the same questions for every candidate; anchored
  ratings). Organizations using the guide should monitor selection rates by group (RUNBOOK section 6).
- **Human review is required.** Only approved questions are shown, rejections need a reason, and the
  exported guide is marked as a draft that needs HR or I-O review.
- **Accommodation and appeal.** The guide should be used with the hiring organization's own
  accommodation and complaint process. Candidates who need an accommodation, or who question a rating,
  go to that process, not to this tool.

## Caveats and recommendations

- One reviewer approved every question. An independent second review is the next step.
- The links between duties, competencies, and questions rest on judgment, not a formal job analysis.
- There are no criterion or inter-rater data, so the bank's validity for any real job is not established.

## Reference

Mitchell, M., Wu, S., Zaldivar, A., Barnes, P., Vasserman, L., Hutchinson, B., Spitzer, E., Raji, I. D.,
& Gebru, T. (2019). Model cards for model reporting. *Proceedings of the Conference on Fairness,
Accountability, and Transparency* (pp. 220–229). https://doi.org/10.1145/3287560.3287596
