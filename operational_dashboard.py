"""Leadership reporting for the three-tier PDi VERIFY catalogue."""

from collections import Counter, defaultdict
from datetime import date

import streamlit as st

from operational_assurance import CATALOGUE, TIERS

DASHBOARD_STYLE = """
<style>
.st-key-verify_leadership {
    --verify-ink: #122d43;
    --verify-muted: #496277;
    --verify-line: #d7e2eb;
    --verify-teal: #0c746b;
}
.st-key-verify_leadership .oa-banner {
    background: linear-gradient(115deg, #132d48 10%, #124e60 100%);
    border: 1px solid #214961;
    border-radius: 18px;
    box-shadow: 0 10px 24px #102e431a;
    min-height: 110px;
    text-align: left;
    justify-content: flex-start;
    padding: 12px 26px;
}
.st-key-verify_leadership .oa-banner strong { border-right: 1px solid #ffffff45; }
.st-key-verify_leadership .oa-banner .oa-title { color: #ffffff; }
.st-key-verify_leadership h3 { color: var(--verify-ink); letter-spacing: -.02em; }
.st-key-verify_leadership [data-testid="stVerticalBlockBorderWrapper"],
.st-key-verify_leadership [data-testid="stVerticalBlock"][border="true"],
.st-key-verify_leadership [data-testid="stDataFrame"] {
    border-color: var(--verify-line);
    border-radius: 13px;
}
.st-key-verify_leadership [class*="st-key-lead_tier_"],
.st-key-verify_leadership [class*="st-key-lead_kpi_"],
.st-key-verify_leadership .st-key-lead_filters {
    background: #ffffff;
    border-radius: 13px;
}
.st-key-verify_leadership [class*="st-key-lead_tier_"] {
    border-top: 3px solid var(--verify-teal);
}
.st-key-verify_leadership .st-key-lead_tier_2 { border-top-color: #3570a4; }
.st-key-verify_leadership .st-key-lead_tier_3 { border-top-color: #66539a; }
.st-key-verify_leadership [class*="st-key-lead_kpi_"] [data-testid="stMetric"] {
    background: transparent;
    border: 0;
    box-shadow: none;
    padding: 0;
}
.st-key-verify_leadership [data-testid="stMetricValue"] { color: var(--verify-ink); }
.st-key-verify_leadership [data-testid="stAlert"] > div { border-radius: 10px; }
.st-key-verify_leadership [data-testid="stExpander"] details {
    background: #ffffff;
    border: 1px solid var(--verify-line);
    border-radius: 13px;
}
.st-key-verify_leadership [data-testid="stExpander"] summary { background: #eef6f7; }
.st-key-verify_leadership [data-testid="stCaptionContainer"] { color: var(--verify-muted); }
@media (max-width: 680px) {
    .st-key-verify_leadership .oa-banner { flex-wrap: wrap; gap: 0; padding: 12px 18px; }
    .st-key-verify_leadership .oa-banner strong { border-right: 0; }
}
</style>
"""


def example_audits():
    """Fictional scenarios, kept outside the submission register."""
    forms = {form["id"]: form for form in CATALOGUE["templates"]}
    scenarios = [
        ("Demo Alpha", "T1-07", "2026-10-08", True),
        ("Demo Alpha", "T1-07", "2026-10-16", True),
        ("Demo Alpha", "T2-10", "2026-10-21", True),
        ("Demo Alpha", "T3-02", "2026-10-27", False),
        ("Demo Bravo", "T1-01", "2026-10-12", False),
        ("Demo Bravo", "T2-01", "2026-10-19", False),
        ("Demo Bravo", "T3-01", "2026-10-26", False),
        ("Demo Alpha", "T1-20", "2026-11-03", 2),
        ("Demo Alpha", "T1-07", "2026-11-07", 0),
        ("Demo Alpha", "T2-03", "2026-11-10", 2),
        ("Demo Alpha", "T2-09", "2026-11-16", 2),
        ("Demo Alpha", "T3-08", "2026-11-25", 0),
        ("Demo Bravo", "T1-23", "2026-11-06", 0),
        ("Demo Bravo", "T1-04", "2026-11-11", 3),
        ("Demo Bravo", "T2-04", "2026-11-18", 2),
        ("Demo Bravo", "T3-09", "2026-11-26", 0),
    ]
    for index, (site, template, audit_date, failed_bar) in enumerate(scenarios, 1):
        form = forms[template]
        responses = [
            {"item": ref, "question": question, "response": "Yes", "bar_rating": bar}
            for ref, question, bar in form["questions"]
        ]
        evidence = {
            1: ("T1-07-Q02", "ISO-A17, day shift: the certificate was available, but the proof-of-isolation record could not be located."),
            2: ("T1-07-Q02", "ISO-A24, night shift: the proof record could not be matched to the isolation certificate."),
            3: ("T2-10-Q02", "Two of six sampled records lacked traceable proof. Both exceptions match the day and night shift findings."),
            11: ("T2-09-Q03", "Nine of ten follow-up records had traceable proof. ISO-A42 remained unverified, so the ten-of-ten criterion was not met."),
        }
        if failed_bar:
            matching_ref, detail = evidence.get(index, (None, "Required verification could not be demonstrated in the fictional sample."))
            finding = next(row for row in responses if (
                row["item"] == matching_ref if matching_ref else row["bar_rating"] == f"BAR {int(failed_bar)}"
            ))
            finding.update(
                response="No", comments_evidence=detail,
                action_owner="Demo Operations Lead", action_due_date="2026-11-05" if index <= 7 else "2026-12-11",
                smart_action="Check the control with the responsible team and repeat the verification.",
            )
            if index in (1, 2):
                finding["immediate_action"] = "Work paused in the exercise and the issue referred to the site controller."
            if index == 11:
                finding.update(smart_action="Keep the action open and commission a targeted resample.",
                               action_owner="Demo Asset Lead", action_due_date="2026-12-11")
        metadata = {"assurance_tier": form["tier"], "template_id": template, "question_version": CATALOGUE["version"]}
        if index in (4, 7):
            metadata.update(
                decision=("Commission a cross-shift recheck of isolation verification" if site == "Demo Alpha"
                          else "Maintain the assurance schedule and widen the sample next month"),
                decision_owner="Demo Asset Lead", decision_review_date="2026-11-20",
                success_measure=(
                    "Sample 10 isolation records across shifts within 30 days. Report whether every sample has traceable proof of verification."
                    if site == "Demo Alpha" else "Record follow-up checks and compare results at the next review"
                ),
            )
        if template == "T3-08":
            metadata.update(
                decision="Test the offshore-to-shore escalation route in the next exercise",
                decision_owner="Demo Emergency Response Lead", decision_review_date="2026-12-18",
                success_measure="Record the time to establish contact and capture any missed handover information",
            )
        if template == "T3-09":
            metadata.update(
                decision="Review the next environmental monitoring sample against the applicable permit conditions",
                decision_owner="Demo Environmental Lead", decision_review_date="2026-12-18",
                success_measure="Trace each sampled result to the relevant condition and monitoring record",
                linked_records="EXAMPLE-13",
            )
        if index == 3:
            metadata["linked_records"] = "EXAMPLE-01, EXAMPLE-02"
        if index == 4:
            metadata["linked_records"] = "EXAMPLE-03"
        if index == 11:
            metadata["linked_records"] = "EXAMPLE-04, EXAMPLE-09"
        yield {
            "audit_id": f"EXAMPLE-{index:02}", "site": site, "audit_date": audit_date,
            "form_name": form["title"], "metadata": metadata, "responses": responses,
        }


def measure(audits):
    counts = Counter(audits=len(audits))
    templates, scored_audits = set(), set()
    findings, repeats = [], defaultdict(set)
    for audit in audits:
        metadata = audit["metadata"]
        audit_id = audit["audit_id"]
        for response in audit["responses"]:
            answer = response.get("response")
            bar = response.get("bar_rating")
            if answer == "N/A":
                counts["N/A"] += 1
            if answer not in ("Yes", "No"):
                continue
            counts["checks"] += 1
            counts["critical_checks"] += bar == "BAR 1"
            counts[answer] += 1
            templates.add(metadata["template_id"])
            scored_audits.add(audit_id)
            if answer == "No":
                counts[bar] += 1
                key = (metadata["template_id"], metadata.get("question_version"), response.get("item"))
                if key[-1]:
                    repeats[key].add(audit_id)
                action_complete = all(
                    str(response.get(field) or "").strip()
                    for field in ("smart_action", "action_owner", "action_due_date")
                )
                counts["actions"] += action_complete
                findings.append((audit, response, key))
    counts["templates"] = len(templates)
    counts["scored_audits"] = len(scored_audits)
    counts["critical_audits"] = len({
        audit["audit_id"] for audit, response, _ in findings if response.get("bar_rating") == "BAR 1"
    })
    return counts, findings, repeats


def rate(numerator, denominator):
    return f"{numerator / denominator:.0%}" if denominator else "—"


def render_case_walkthrough(rows):
    records = {row["audit_id"]: row for row in rows}
    if not {"EXAMPLE-01", "EXAMPLE-02", "EXAMPLE-03", "EXAMPLE-04"}.issubset(records):
        return

    decision = records["EXAMPLE-04"]["metadata"]
    with st.expander("Walkthrough · From an isolation finding to a leadership decision", expanded=True):
        frontline, operational, strategic = st.columns(3)
        frontline.markdown("**Tier 1 · Detect the repeat**")
        frontline.write("Two frontline checks at Demo Alpha found that proof of isolation could not be traced to the certificate. The cases occurred on day and night shifts.")
        frontline.caption("EXAMPLE-01 and EXAMPLE-02")
        operational.markdown("**Tier 2 · Test for a wider issue**")
        operational.write("In the Tier 2 sample, 4 of 6 isolation records had traceable proof. The two exceptions match the frontline findings.")
        operational.caption("EXAMPLE-03 · Linked frontline checks")
        strategic.markdown("**Tier 3 · Decide how to test improvement**")
        strategic.write(decision["decision"] + ". " + decision["success_measure"])
        strategic.caption("EXAMPLE-04 · Accountable owner: " + decision["decision_owner"])


def render_tier_summary(rows):
    st.subheader("Leadership summary by tier")
    for column, (tier, (name, _)) in zip(st.columns(3), TIERS.items()):
        column = column.container(border=True, key=f"lead_tier_{tier}")
        audits = [audit for audit in rows if audit["metadata"]["assurance_tier"] == tier]
        counts, findings, repeats = measure(audits)
        column.markdown(f"**Tier {tier} · {name}**")
        if not counts["checks"]:
            column.write(f'{counts["audits"]} records with no scored checks.' if audits else
                         "No evidence in this selection.")
        else:
            column.write(f'{counts["scored_audits"]} scored records across {counts["templates"]} templates. '
                         f'{counts["BAR 1"]} BAR 1 and {counts["BAR 2"]} BAR 2 findings.')
        if findings:
            audit, finding, _ = min(findings, key=lambda item: (
                item[1].get("bar_rating") or "Unknown", -len(repeats.get(item[2], ())),
            ))
            column.caption(f'{finding.get("bar_rating")} priority · {audit["site"]} · {audit["form_name"]}')
        if tier == 3 and audits:
            decisions = [audit for audit in audits if audit["metadata"].get("decision")]
            passed = sum(0 < len(due) and due < date.today().isoformat()
                         for audit in decisions for due in [audit["metadata"].get("decision_review_date") or ""])
            column.write(f"{len(decisions)} leadership decisions recorded. {passed} recorded review dates have passed.")


def render_operational_dashboard(banner, audits):
    with st.container(key="verify_leadership"):
        st.markdown(DASHBOARD_STYLE, unsafe_allow_html=True)
        render_leadership_content(banner, audits)


def render_leadership_content(banner, audits):
    banner("Operational Assurance", "Leadership review")
    submitted = [
        audit for audit in audits
        if audit["metadata"].get("template_id") and audit["metadata"].get("assurance_tier") in TIERS
    ]
    filters = st.container(border=True, key="lead_filters")
    left, middle, right = filters.columns(3)
    source = left.selectbox(
        "Data source", ["Illustrative demo", "This session's submissions"],
        index=1 if submitted else 0, key="oa-dashboard-source",
    )
    rows = list(example_audits()) if source == "Illustrative demo" else submitted
    sites = sorted({audit["site"] for audit in rows})
    site = middle.selectbox("Site / installation", [None, *sites],
                            format_func=lambda name: name or "All sites")
    rows = [audit for audit in rows if site is None or audit["site"] == site]
    months = sorted({a["audit_date"][:7] for a in rows if a.get("audit_date")}, reverse=True)
    month = right.selectbox("Audit month", [None, *months], format_func=lambda value: value or "All dates")
    rows = [audit for audit in rows if not month or audit["audit_date"].startswith(month)]
    if source == "Illustrative demo":
        st.caption("Fictional cases for demonstration.")
    if not rows:
        st.info("No assurance records for this selection.")
        return

    counts, findings, repeats = measure(rows)
    repeat_count = sum(len(ids) > 1 for ids in repeats.values())
    st.subheader("Leadership priorities")
    if counts["BAR 1"]:
        st.error(f'{counts["BAR 1"]} critical findings across {counts["critical_audits"]} audits. '
                 'Confirm the current control status and review the immediate response with the accountable team.')
    elif not counts["checks"]:
        st.warning("No applicable checks were scored in this selection.")
    else:
        st.info(f'No BAR 1 failures were recorded in {counts["scored_audits"]} scored audits. '
                f'The evidence covers {counts["templates"]} of {len(CATALOGUE["templates"])} catalogue templates.')
    if repeat_count:
        subject = "1 check" if repeat_count == 1 else f"{repeat_count} checks"
        st.warning(f"{subject} failed in more than one audit. Review common causes and resample after action.")
    if source == "Illustrative demo" and any(a["audit_id"] == "EXAMPLE-11" for a in rows):
        st.warning("Demo Alpha follow-up: 9 of 10 isolation records had traceable proof. "
                   "The October decision required 10 of 10. Keep the action open and resample. "
                   "Demo Asset Lead · due 11 December · EXAMPLE-11.")
    missing_tiers = [name for tier, (name, _) in TIERS.items()
                     if not any(a["metadata"]["assurance_tier"] == tier and
                                any(r.get("response") in ("Yes", "No") for r in a["responses"]) for a in rows)]
    if missing_tiers:
        st.caption("Tiers without scored evidence · " + ", ".join(missing_tiers))

    coverage, critical, recurrence, action = [
        column.container(border=True, key=f"lead_kpi_{index}")
        for index, column in enumerate(st.columns(4), 1)
    ]
    coverage.metric("Templates sampled", f'{counts["templates"]} / {len(CATALOGUE["templates"])}')
    coverage.caption(f'{counts["audits"]} records · {counts["scored_audits"]} with scored evidence')
    critical.metric("Critical findings · BAR 1", counts["BAR 1"])
    critical.caption(f'{counts["critical_checks"]} BAR 1 checks scored')
    recurrence.metric("Repeated failed checks", repeat_count)
    recurrence.caption("Same template, version and question in at least two audits")
    action.metric("Findings with assigned actions", rate(counts["actions"], counts["No"]))
    action.caption(f'{counts["actions"]} / {counts["No"]} findings with action, owner and due date')

    render_tier_summary(rows)

    if source == "Illustrative demo":
        render_case_walkthrough(rows)

    st.subheader("Evidence by assurance tier")
    summary = []
    for tier, (name, _) in TIERS.items():
        tier_rows = [audit for audit in rows if audit["metadata"]["assurance_tier"] == tier]
        subset, _, _ = measure(tier_rows)
        summary.append({
            "Assurance tier": f"{tier} · {name}",
            "Audits / reviews": subset["audits"], "Templates sampled": f'{subset["templates"]} / 10',
            "Scored checks": subset["checks"], "N/A": subset["N/A"],
            "Conformance": rate(subset["Yes"], subset["checks"]),
            "BAR 1": subset["BAR 1"], "BAR 2": subset["BAR 2"], "BAR 3": subset["BAR 3"],
        })
    st.dataframe(summary, hide_index=True)
    st.caption("Conformance is Yes divided by Yes plus No. Template coverage describes the catalogue sample. Planned assurance and action closure require their own records.")

    if findings:
        st.subheader("Findings to follow up")
        ranked = sorted(findings, key=lambda item: (
            {"BAR 1": 1, "BAR 2": 2, "BAR 3": 3}.get(item[1].get("bar_rating"), 4),
            -len(repeats.get(item[2], ())), item[1].get("action_due_date") or "9999-12-31",
        ))
        st.dataframe([{
            "BAR": response.get("bar_rating"), "Site": audit["site"], "Audit": audit["audit_id"],
            "Check": response.get("question"), "Evidence": response.get("comments_evidence"),
            "Audits with this failure": len(repeats.get(key, ())) or 1,
            "Immediate response": response.get("immediate_action"), "Action": response.get("smart_action"),
            "Owner": response.get("action_owner"), "Due date": response.get("action_due_date"),
        } for audit, response, key in ranked], hide_index=True)

    decisions = [audit for audit in rows if audit["metadata"]["assurance_tier"] == 3 and audit["metadata"].get("decision")]
    if decisions:
        st.subheader("Strategic decisions")
        today = date.today().isoformat()
        st.dataframe([{
            "Site": audit["site"], "Review": audit["audit_id"], "Decision": meta["decision"],
            "Linked evidence": meta.get("linked_records"),
            "Owner": meta.get("decision_owner"), "Review date": meta.get("decision_review_date"),
            "Review timing": "Date passed" if meta.get("decision_review_date") and meta["decision_review_date"] < today else "—",
            "Success measure": meta.get("success_measure"),
        } for audit in decisions for meta in [audit["metadata"]]], hide_index=True)
        st.caption("Review timing reflects the recorded date. Completion status is unavailable.")
