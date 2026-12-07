"""Tiered operational assurance forms for the standalone demo."""

import json
from datetime import date
from pathlib import Path

import streamlit as st

from scoring import score_responses, validate_responses


CATALOGUE = json.loads(
    Path(__file__).with_name("operational_templates.json").read_text(encoding="utf-8")
)
TIERS = {
    1: ("Frontline Verification", "Verify controls for a specific task, activity or location."),
    2: ("Operational Assurance", "Review a sample to assess how consistently controls are applied."),
    3: ("Strategic Assurance", "Review assurance evidence and record leadership decisions."),
}
CONTEXT_FIELDS = {
    1: (
        ("responsible_person", "Site controller / responsible person"),
        ("work_phase", "Work phase / shift"),
    ),
    2: (
        ("sample_period", "Sample period"),
        ("sample_basis", "Population, sample size and selection basis"),
        ("linked_records", "Sampled audit or evidence references"),
    ),
    3: (
        ("review_period", "Review period"),
        ("linked_records", "Linked audits / evidence references"),
        ("risk_barrier", "Risk / barrier references"),
    ),
}


def submit_template(template, sections, prefix, question_values, save_audit):
    state = st.session_state
    tier = template["tier"]
    rows = question_values(prefix, sections, state)
    field_names = ("site", "team", "auditor", "auditor_role", "reference", "description",
                   "criterion", "positives", "decision", "decision_owner", "success_measure")
    metadata = {name: state.get(f"{prefix}-{name}", "").strip() for name in field_names}
    for name, _ in CONTEXT_FIELDS[tier]:
        metadata[name] = state.get(f"{prefix}-{name}", "").strip()
    due = state.get(f"{prefix}-review_due")
    metadata.update(
        audit_date=str(state[f"{prefix}-audit_date"]),
        decision_review_date=str(due) if due else "",
        template_id=template["id"],
        assurance_tier=tier,
        question_version=CATALOGUE["version"],
    )

    errors = []
    if not all(metadata[field] for field in ("site", "auditor", "criterion")):
        errors.append("Enter the site, auditor and applicable assessment criterion")
    errors.extend(validate_responses(rows))
    errors.extend(
        f"{row['item']}: record why this check is not applicable"
        for row in rows
        if row["response"] == "N/A" and not row["comments_evidence"].strip()
    )
    if metadata["decision"] and not (metadata["decision_owner"] and due and metadata["success_measure"]):
        errors.append("Enter a decision owner, review date and success measure")
    notice_key = f"{prefix}-notice"
    if errors:
        state[notice_key] = ("error", "; ".join(errors))
        return

    result = score_responses(rows) or "Not assessed"
    form_name = f"Tier {tier} · {template['title']}"
    try:
        audit_id = save_audit(form_name, metadata, rows, summary=result)
    except Exception:
        state[notice_key] = ("error", "The audit could not be saved. Your answers are still available.")
        return

    for key in list(state.keys()):
        if key.startswith((f"{prefix}-", *(f"{field}-{prefix}-" for field in
                           ("evidence", "act", "owner", "due", "immediate")))):
            del state[key]
    state[notice_key] = ("success", f"Submitted: {audit_id} · {result}")


def render_assurance_templates(banner, purpose, questions, question_values, save_audit):
    banner("Operational Assurance", "Assurance templates")
    tier = st.radio(
        "Assurance tier", list(TIERS), horizontal=True, key="oa-tier",
        format_func=lambda number: f"Tier {number} · {TIERS[number][0]}",
    )
    templates = {item["id"]: item for item in CATALOGUE["templates"] if item["tier"] == tier}
    selected = st.selectbox(
        "Audit template", list(templates), key=f"oa-template-choice-{tier}",
        format_func=lambda ident: templates[ident]["title"],
    )
    template = templates[selected]
    prefix = f"oa-{selected}"
    st.subheader(template["title"])
    st.caption(f"{selected} · Version {CATALOGUE['version']} · {len(template['questions'])} scored questions")

    left, middle, right = st.columns(3)
    left.text_input("Site / installation", key=f"{prefix}-site")
    middle.text_input("Team / area", key=f"{prefix}-team")
    right.date_input("Date of audit", date.today(), format="DD/MM/YYYY", key=f"{prefix}-audit_date")
    left, middle, right = st.columns(3)
    left.text_input("Auditor", key=f"{prefix}-auditor")
    middle.text_input("Auditor role", key=f"{prefix}-auditor_role")
    right.text_input("Audit reference", key=f"{prefix}-reference")
    st.text_input("Description / scope", key=f"{prefix}-description")
    st.text_input("Applicable criterion / source reference", key=f"{prefix}-criterion",
                  help="Enter the local procedure, performance standard or permit condition used to assess the evidence.")
    for field, label in CONTEXT_FIELDS[tier]:
        st.text_input(label, key=f"{prefix}-{field}")

    purpose(TIERS[tier][1])
    with st.expander("Barrier Assurance Rating and reference guidance"):
        st.write("BAR 1 checks a critical control. A No requires an immediate response and escalation under the applicable arrangements.")
        st.write("BAR 2 checks a key operational control. A No requires correction and follow-up.")
        st.write("BAR 3 checks a supporting management or learning control. A No requires an improvement action.")
        st.caption("Preset demo ratings. Record evidence for Yes and No and a reason for N/A. Only use N/A when the criterion is outside scope.")
        for ref in template["references"]:
            name, url = CATALOGUE["sources"][ref]
            st.markdown(f"[{name}]({url})")

    st.markdown('<div class="blackbar">QUESTIONS</div>', unsafe_allow_html=True)
    st.caption(f"Evidence to look for: {template['evidence']}")
    sections = [(TIERS[tier][0], template["questions"])]
    questions(prefix, sections)
    st.text_area("Positive observations", key=f"{prefix}-positives")
    if tier == 3:
        st.text_area("Leadership decision", key=f"{prefix}-decision")
        left, right = st.columns(2)
        left.text_input("Decision owner", key=f"{prefix}-decision_owner")
        right.date_input("Review date", value=None, format="DD/MM/YYYY", key=f"{prefix}-review_due")
        st.text_input("Success measure", key=f"{prefix}-success_measure")

    st.button("Submit Audit", type="primary", key=f"{prefix}-submit",
              on_click=submit_template, args=(template, sections, prefix, question_values, save_audit))
    notice = st.session_state.pop(f"{prefix}-notice", None)
    if notice:
        (st.success if notice[0] == "success" else st.error)(notice[1])
