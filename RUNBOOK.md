# Runbook

How to run, deploy, change, monitor, and recover the Structured Interview Questions Builder (v1.0).
Owner: project owner (repository admin). Synthetic data only.

## 1. Environment

| Item | Value |
|---|---|
| Hosting | Streamlit Community Cloud, deployed from the `main` branch of this repository |
| Entry point | `app.py` |
| Python | 3.10 or later |
| Dependencies | `requirements.txt` (streamlit, python-docx) |
| Environment variables | None |
| Secrets | None. If a secret is ever needed, store it in Streamlit Cloud **Settings → Secrets**, read it with `st.secrets`, and never commit it. Add `.streamlit/secrets.toml` to `.gitignore` first. |
| Data store | `roles.json` in the repository (synthetic). No database. Session data lives in the browser session only. |
| Logging | No application logging or analytics. Streamlit Cloud keeps platform logs (**Manage app → logs**). Usage counts appear only in each exported guide's review log. |

## 2. Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 3. Deploy and release

1. Commit changes to `main`. Streamlit Cloud redeploys automatically within a few minutes.
2. Open the live app in a private browser window and run the smoke test (section 5).
3. Tag the release on GitHub: **Releases → Draft a new release → Choose a tag → `v1.0` → target `main`**.
   Paste the version's CHANGELOG entry into the release notes and publish.
4. Update the version line in `README.md` if it changed.

**Uploading through the GitHub website:** macOS hides folders that start with a dot, so
`.streamlit/config.toml` may not be included in a drag-and-drop upload. Create it with
**Add file → Create new file**, type `.streamlit/config.toml` as the name, and paste the contents.
Delete any old `config.toml` in the repository root.

## 4. Change the question bank

All bank changes go through a human reviewer. The app shows only questions with status `approved`.

1. See open proposals: `python tools/apply_review.py status`
2. Record a decision for each one (`accept`, `accept --alternate`, `edit`, or `decline`). Action 1
   questions stay `pending_review` until the re-sort; then run `approve`.
3. Rerun the coverage simulation and save new results: `python validation/simulate_draws.py`
4. Have a second run checked independently, on another machine or by another person:
   `python validation/simulate_draws.py --compare`. Record the result in the CHANGELOG.
5. Commit `roles.json` and `validation/results/`, then run the smoke test.

New AI-drafted questions enter `roles.json` with status `pending_review` and are never shown until a
reviewer approves them.

## 5. Smoke test (about 5 minutes, after every deploy)

1. The app loads in a private window, with the MiM purple theme and the warning banner.
2. Choose each role in step 1; step 2 shows "Draws 5 questions from N reviewed questions".
3. Generate a set; check **Keep** on one question; generate again. The kept question stays.
4. In step 3, reject one question without a reason. Export is blocked and a warning shows.
5. Add a reason; download the guide; open it in Word. Each question sits on its own page with anchors and notes.
6. Confirm the set locks after download.

## 6. Monitoring

There is no live telemetry by design. During any pilot, the owner reviews these weekly:

| Signal | Source | Action threshold |
|---|---|---|
| App availability | Smoke test, Streamlit Cloud status | Any failure, then follow section 7 |
| Question rejected or swapped often | Review logs from exported guides shared by pilot users | A question rejected for "Potentially biased wording" even once, or for any reason in more than 1 of 4 guides: send it back to review |
| Coverage | `validation/simulate_draws.py` after every bank change | Any set that fails a check |
| Adverse impact (live use only) | Applicant-flow records kept by the hiring organization, never in this app | Selection rate for any group below 4/5 of the highest group's rate (29 CFR 1607.4D): pause use and review the questions |

## 7. Incident response

**Stop rules.** Take the app offline (Streamlit Cloud: **Manage app → ⋮ → Delete app**, or make it private) if:
- candidate names, resumes, or other personal data are found entered in the app or in a shared guide;
- the app shows a question that is not `approved`, or the coverage simulation fails;
- a live question is judged biased or not job-related and cannot be removed within one day;
- a secret or credential is found in the repository.

**Steps**
1. **Contain.** Apply the stop rule. If a secret leaked, revoke it first.
2. **Assess.** Record what happened, when, which version, and who was affected.
3. **Fix.** Revert to the last good version: on GitHub, open the last good tag, restore the affected files
   to `main`, or set a question's status back to `pending_review`.
4. **Verify.** Run the simulation and the smoke test, then redeploy.
5. **Record.** Add an entry to the CHANGELOG and tell pilot users what changed.
