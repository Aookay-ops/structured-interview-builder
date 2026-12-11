"""Structured Interview Questions Builder (v1.0, question bank, Word export, mock mode).

Synthetic data only. Outputs are drafts, not validated assessment material.
This tool does not score candidates or make hiring decisions.

Questions come from a competency bank in roles.json. Only human-approved questions
(status "approved") are ever drawn. Draw logic lives in bank.py, shared with the
validation simulation. Theme lives in .streamlit/config.toml.
"""
import io
import json
import random
from collections import Counter
from datetime import datetime
from pathlib import Path

import streamlit as st

import bank as qbank
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).parent
DATA = json.loads((HERE / "roles.json").read_text(encoding="utf-8"))
ROLES = {r["id"]: r for r in DATA["roles"]}
BANK = DATA["competencies"]
SET_SIZE = qbank.SET_SIZE
NOTE_LINES = 8
STATUSES = ["Draft", "Approved", "Rejected"]
EXPERIENCE_NOTE = ("Candidates may draw examples from paid work, school, volunteering, caregiving, or community "
                   "settings. Rate the behavior described, not where it happened.")
BETWEEN_NOTE = "A 2 or 4 means the answer falls between the anchors above and below it."
REJECT_REASONS = ["Not job-related", "Unclear wording", "Potentially biased wording", "Duplicate", "Other"]
STEPS = ["1. Choose a role", "2. Questions & anchors", "3. Review & export"]

st.set_page_config(page_title="Structured Interview Builder", page_icon=str(HERE / "assets/mim-symbol.png"),
                   layout="wide")
st.logo(str(HERE / "assets/mim-symbol.png"), size="large")

# ---- Session state (nothing is saved after the tab closes) ----
ss = st.session_state
ss.setdefault("role_id", None)
ss.setdefault("qitems", [])        # current set: uid, qid, competency, question, examples, status, reason, note
ss.setdefault("seen", {})          # competency -> question ids already shown this session (no repeats)
ss.setdefault("rejected_log", [])  # rejected items that were swapped out, kept for the review log
ss.setdefault("metrics", {"sets": 0, "swaps": 0})
ss.setdefault("swapped_out", Counter())
ss.setdefault("locked", False)
ss.setdefault("uid", 0)
ss.setdefault("step", STEPS[0])    # active tab; buttons below set it to move between steps


def approved(comp):
    return qbank.approved(BANK, comp)


def new_item(comp, q):
    """A question in the current set. Widget keys are seeded here so step 2 (Keep) and
    step 3 (Decision) always show the same status."""
    ss.uid += 1
    ss.seen.setdefault(comp, set()).add(q["id"])
    uid = ss.uid
    ss[f"k_{uid}"], ss[f"s_{uid}"] = False, "Draft"
    return {"uid": uid, "qid": q["id"], "competency": comp, "question": q["text"],
            "examples": q.get("anchor_examples", {}), "status": "Draft", "reason": None, "note": ""}


def find_item(uid):
    return next(it for it in ss.qitems if it["uid"] == uid)


def sync_from_keep(uid):
    """Step 2: the Keep box approves a question (or returns it to Draft)."""
    it = find_item(uid)
    it["status"] = "Approved" if ss[f"k_{uid}"] else "Draft"
    if it["status"] == "Approved":
        it["reason"], it["note"] = None, ""
    ss[f"s_{uid}"] = it["status"]


def sync_from_decision(uid):
    """Step 3: the Decision radio updates the Keep box in step 2."""
    it = find_item(uid)
    it["status"] = ss[f"s_{uid}"]
    ss[f"k_{uid}"] = it["status"] == "Approved"


def go_to(step):
    ss.step = step


def choose_role(rid):
    """Step 1: a role card's button selects the role and opens step 2."""
    if ss.role_id != rid:
        ss.role_id = rid
        reset_role()
    ss.step = STEPS[1]


def reset_role():
    ss.qitems, ss.seen, ss.rejected_log = [], {}, []
    ss.metrics, ss.swapped_out, ss.locked = {"sets": 0, "swaps": 0}, Counter(), False


def log_if_rejected(it):
    if it["status"] == "Rejected" and it["reason"]:
        ss.rejected_log.append(dict(it))


def generate_set():
    """Keep approved questions; refill to SET_SIZE so every competency is covered at least once."""
    role = ROLES[ss.role_id]
    keep = [it for it in ss.qitems if it["status"] == "Approved"]
    for it in ss.qitems:
        if it["status"] != "Approved":
            log_if_rejected(it)
            ss.swapped_out[it["qid"]] += 1
    picks = qbank.fill_set(role["competencies"], BANK, [(it["competency"], it["qid"]) for it in keep],
                           ss.seen, random, SET_SIZE)
    items = keep + [new_item(comp, q) for comp, q in picks]
    order = {c: i for i, c in enumerate(role["competencies"])}
    ss.qitems = sorted(items, key=lambda it: order[it["competency"]])
    ss.metrics["sets"] += 1


def swap(uid):
    i = next(k for k, it in enumerate(ss.qitems) if it["uid"] == uid)
    old = ss.qitems[i]
    q = qbank.draw(BANK, old["competency"], {it["qid"] for it in ss.qitems}, ss.seen, random)
    if q is None:
        st.toast(f"No other approved questions for {old['competency']} yet.")
        return
    log_if_rejected(old)
    ss.swapped_out[old["qid"]] += 1
    ss.metrics["swaps"] += 1
    ss.qitems[i] = new_item(old["competency"], q)


def lock_set():
    ss.locked = True


PURPLE, SLATE = RGBColor(0x5B, 0x2C, 0xA3), RGBColor(0x2D, 0x3E, 0x50)


def build_guide_docx(role, approved_items, rejected):
    """Interviewer guide as a Word file: same questions and anchors for every candidate,
    blank lines for the interviewer's own rating and notes. The app itself never scores anyone."""
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size, normal.font.color.rgb = "Calibri", Pt(11), SLATE
    for lvl in (1, 2, 3):
        doc.styles[f"Heading {lvl}"].font.color.rgb = PURPLE

    doc.add_heading(f"Interview Guide: {role['title']}", level=1)
    doc.add_paragraph(DATA["organization"])
    note = doc.add_paragraph()
    note.add_run("DRAFT. Requires HR/I-O review before use. ").bold = True
    note.add_run(f"Generated {datetime.now():%B %d, %Y}. Ask every candidate for this opening the same "
                 "questions, in this order, and rate each answer against its anchors before moving on. "
                 + EXPERIENCE_NOTE + " " + BETWEEN_NOTE)
    doc.add_paragraph("Candidate: ____________________   Interviewer: ____________________   "
                      "Date: __________")

    for n, it in enumerate(approved_items, start=1):
        # Keep each question block (heading, prompt, anchors, rating line) on one page.
        h = doc.add_heading(f"Question {n}: {it['competency']}", level=2)
        h.paragraph_format.keep_with_next = True
        d = doc.add_paragraph(BANK[it["competency"]]["definition"])
        d.runs[0].italic, d.paragraph_format.keep_with_next = True, True
        qp = doc.add_paragraph()
        qp.add_run(it["question"]).bold = True
        qp.paragraph_format.keep_with_next = True
        table = doc.add_table(rows=1, cols=2)
        table.style, table.alignment = "Light Grid Accent 1", WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        hdr = table.rows[0].cells
        hdr[0].text, hdr[1].text = "Rating", "What the answer looks like"
        for level, text in BANK[it["competency"]]["anchors"].items():
            row = table.add_row().cells
            row[0].text, row[1].text = level, text
            if it["examples"].get(level):
                ex = row[1].add_paragraph()
                ex.add_run("Example for this question: ").bold = True
                ex.add_run(it["examples"][level]).italic = True
        table.columns[0].width, table.columns[1].width = Inches(0.8), Inches(5.7)
        for row in table.rows:
            row.cells[0].width, row.cells[1].width = Inches(0.8), Inches(5.7)
            row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.keep_with_next = True
        r = doc.add_paragraph("Rating (1–5): ______")
        r.paragraph_format.space_before, r.paragraph_format.keep_with_next = Pt(10), True
        notes = doc.add_paragraph("Notes on the candidate's answer (situation, actions, result):")
        notes.paragraph_format.keep_with_next = True
        for line in range(NOTE_LINES):  # room to write during the interview; kept on the same page
            ln = doc.add_paragraph("_" * 78)
            ln.paragraph_format.space_before = Pt(8)
            ln.paragraph_format.keep_with_next = line < NOTE_LINES - 1

    doc.add_page_break()
    doc.add_heading("Review log (for HR records)", level=2)
    doc.add_paragraph(f"Question IDs used: {', '.join(it['qid'] for it in approved_items)}", style="List Bullet")
    doc.add_paragraph(f"Question sets generated: {ss.metrics['sets']}", style="List Bullet")
    doc.add_paragraph(f"Single-question swaps: {ss.metrics['swaps']}", style="List Bullet")
    if ss.swapped_out:
        doc.add_paragraph("Swapped out (question id: times): " + ", ".join(
            f"{k}: {v}" for k, v in ss.swapped_out.most_common()), style="List Bullet")
    if rejected:
        doc.add_heading("Rejected questions", level=3)
        for it in rejected:
            why = it["reason"] + (f": {it['note']}" if it["note"] else "")
            doc.add_paragraph(f"[{it['competency']}] ({it['qid']}) {it['question']} Reason: {why}",
                              style="List Bullet")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


st.title("Structured Interview Questions Builder")
st.caption(DATA["organization"])
st.warning("Draft tool, mock mode. Do not enter names, resumes, or any candidate information.")
with st.expander("How this tool works (read first)", expanded=True):
    st.markdown(
        "This tool helps a hiring manager build a **structured interview**: every candidate for an "
        "opening gets the same job-related questions, rated against the same descriptions of weak, "
        "solid, and strong answers.\n\n"
        "1. **Choose a role** to see its duties and the competencies the interview measures.\n"
        "2. **Questions & anchors**: generate 5 questions from a human-reviewed bank, read the "
        "rating anchors, and check **Keep** on the questions you want. Kept questions stay when you "
        "generate a new set.\n"
        "3. **Review & export**: final review. Reword, reject (with a reason), or swap any question. "
        "Every question must be kept (approved) or rejected before you can download the Word "
        "interview guide.\n\n"
        "Use the buttons at the bottom of each step, or the numbered tabs just below, to move between "
        "steps. The tool never scores candidates.")

tab1, tab2, tab3 = st.tabs(STEPS, key="step", on_change="rerun")

# ---- Step 1: role descriptions + selection ----
with tab1:
    st.subheader("Open roles")
    st.write("Read the roles below, then click **Build questions for this role** on the one you are "
             "hiring for. That takes you straight to step 2.")
    cols = st.columns(len(ROLES))
    for col, role in zip(cols, ROLES.values()):
        with col, st.container(border=True):
            st.markdown(f"### {role['title']}")
            st.write(role["summary"])
            st.markdown("**Key duties**\n" + "\n".join(f"- {d}" for d in role["duties"]))
            st.markdown("**Competencies**\n" + "\n".join(
                f"- **{c}**: {BANK[c]['definition']}" for c in role["competencies"]))
            chosen = ss.role_id == role["id"]
            st.button("✓ Selected: continue to step 2" if chosen else "Build questions for this role",
                      key=f"pick_{role['id']}", type="primary" if chosen else "secondary",
                      on_click=choose_role, args=(role["id"],), width="stretch",
                      help="Switching roles clears any questions already generated." if ss.qitems
                      and not chosen else None)

role = ROLES.get(ss.role_id)

# ---- Step 2: draw from the bank ----
with tab2:
    if not role:
        st.info("Choose a role in step 1 first.")
    else:
        st.subheader(role["title"])
        bank_size = sum(len(approved(c)) for c in role["competencies"])
        st.write(f"Draws {SET_SIZE} questions from {bank_size} reviewed questions in the bank, "
                 "with at least one per competency.")
        label = "Generate questions" if not ss.qitems else "Generate new set (kept questions stay)"
        st.button(label, type="primary", on_click=generate_set, disabled=ss.locked)
        if ss.locked:
            st.info("This set is locked because the guide was exported. Every candidate for this "
                    "opening should get the same questions.")
        if ss.qitems:
            st.caption(EXPERIENCE_NOTE + " " + BETWEEN_NOTE)
        for it in ss.qitems:
            c1, c2 = st.columns([6, 1], vertical_alignment="center")
            with c1:
                with st.expander(f"[{it['competency']}] {it['question']}"):
                    for level, text in BANK[it["competency"]]["anchors"].items():
                        st.write(f"**{level}**: {text}")
                        if it["examples"].get(level):
                            st.caption(f"Example for this question: {it['examples'][level]}")
            with c2:
                st.checkbox("Keep", key=f"k_{it['uid']}", on_change=sync_from_keep, args=(it["uid"],),
                            disabled=ss.locked, help="Keep this question. Kept questions stay when you "
                            "generate a new set.")
        if ss.qitems:
            kept = sum(it["status"] == "Approved" for it in ss.qitems)
            st.info(f"{kept} of {len(ss.qitems)} kept. Check **Keep** on the questions you want, or "
                    "generate a new set to replace the ones you didn't keep. When you're done, continue "
                    "to step 3 for a final review and download.")
            st.button("Continue to step 3: Review & export", type="primary", on_click=go_to,
                      args=(STEPS[2],))

# ---- Step 3: review, swap, export ----
with tab3:
    if not ss.qitems:
        st.info("Generate questions in step 2 first.")
    else:
        st.caption("Kept questions from step 2 arrive here as Approved. Give every question a decision: "
                   "Approved, or Rejected with a reason. Questions still in Draft block the download.")
    for n, it in enumerate(ss.qitems, start=1):
        uid = it["uid"]
        it["question"] = st.text_area(f"Question {n} ({it['competency']})", it["question"],
                                      key=f"q_{uid}", disabled=ss.locked)
        c1, c2 = st.columns([4, 1])
        with c1:
            it["status"] = st.radio("Decision", STATUSES, horizontal=True, key=f"s_{uid}",
                                    on_change=sync_from_decision, args=(uid,), disabled=ss.locked)
        with c2:
            st.button("Swap question", key=f"swap_{uid}", on_click=swap, args=(uid,),
                      disabled=ss.locked or it["status"] == "Approved",
                      help="Replace with a different reviewed question for the same competency.")
        if it["status"] == "Rejected":
            it["reason"] = st.selectbox("Reason for rejecting (required)", REJECT_REASONS, index=None,
                                        placeholder="Choose a reason", key=f"r_{uid}", disabled=ss.locked)
            if it["reason"] == "Other":
                it["note"] = st.text_input("Briefly describe the reason (no candidate information)",
                                           key=f"n_{uid}", disabled=ss.locked)
            if not it["reason"]:
                st.error("Choose a reason, or swap this question for another.")
        else:
            it["reason"], it["note"] = None, ""
        st.divider()

    approved_items = [it for it in ss.qitems if it["status"] == "Approved"]
    rejected = [it for it in ss.qitems if it["status"] == "Rejected"] + ss.rejected_log
    missing_reason = [n for n, it in enumerate(ss.qitems, start=1)
                      if it["status"] == "Rejected" and not it["reason"]]
    drafts = [n for n, it in enumerate(ss.qitems, start=1) if it["status"] == "Draft"]
    blockers = []
    if drafts:
        blockers.append(f"Still in Draft: question {', '.join(map(str, drafts))}. Mark each one Approved "
                        "or Rejected, or swap it for another question.")
    if missing_reason:
        blockers.append(f"Rejected without a reason: question {', '.join(map(str, missing_reason))}. "
                        "Choose a reason for each one.")
    if not approved_items:
        blockers.append("No approved questions yet. Approve at least one question.")
    if ss.qitems:
        if blockers:
            st.warning("**The download is locked until every question has a decision.** This keeps the "
                       "human review step in place: nothing goes into the guide that a person hasn't "
                       "approved.\n\n" + "\n".join(f"- {b}" for b in blockers))
        st.download_button("Download interview guide (Word) and lock this set",
                           build_guide_docx(role, approved_items, rejected) if not blockers else b"",
                           file_name=f"interview_guide_{role['id']}.docx",
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                           on_click=lock_set, disabled=bool(blockers), type="primary")
        if ss.locked:
            st.button("Unlock to edit", on_click=lambda: ss.update(locked=False),
                      help="Only unlock if no candidates have been interviewed with this set yet.")
    if ss.qitems:
        counts = Counter(it["reason"] for it in rejected if it["reason"])
        reasons = ", ".join(f"{r} {n}" for r, n in counts.items())
        st.caption(f"Approved: {len(approved_items)} · Rejected: {len(rejected)}"
                   f"{f' ({reasons})' if reasons else ''} · In set: {len(ss.qitems)} · "
                   f"Sets generated: {ss.metrics['sets']} · Swaps: {ss.metrics['swaps']}")
