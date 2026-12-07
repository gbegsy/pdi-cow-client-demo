"""Assurance KPIs for the three-tier PDi VERIFY catalogue."""

from collections import Counter

import streamlit as st

from operational_assurance import CATALOGUE, TIERS


def example_audits():
    """A fictional dataset for the dashboard, independent of submitted audits."""
    examples = []
    for tier in TIERS:
        templates = [form for form in CATALOGUE["templates"] if form["tier"] == tier][:2]
        for index, form in enumerate(templates):
            responses = [
                {"response": "Yes", "bar_rating": bar, "smart_action": ""}
                for _, _, bar in form["questions"]
            ]
            if index == 0:
                finding = next((row for row in responses if row["bar_rating"] == "BAR 1"), responses[0])
                finding.update(response="No", smart_action="Verify the control and record the result.")
            examples.append({
                "site": ("Demo Alpha", "Demo Bravo")[index],
                "metadata": {"assurance_tier": tier, "decision": "Review barrier evidence" if tier == 3 else ""},
                "responses": responses,
            })
    return examples


def measure(audits):
    counts = Counter(audits=len(audits))
    for audit in audits:
        counts["decisions"] += bool(audit["metadata"].get("decision", "").strip())
        for response in audit["responses"]:
            answer = response.get("response")
            if answer in ("Yes", "No"):
                counts["applicable"] += 1
            if answer == "Yes":
                counts["yes"] += 1
            elif answer == "No":
                counts[response.get("bar_rating")] += 1
                counts["actions"] += bool(response.get("smart_action", "").strip())
    return counts


def conformance(counts):
    return f'{counts["yes"] / counts["applicable"]:.0%}' if counts["applicable"] else "—"


def render_operational_dashboard(banner, audits):
    banner("Operational Assurance", "Assurance performance across all three tiers")
    submitted = [
        audit for audit in audits
        if audit["metadata"].get("template_id") and audit["metadata"].get("assurance_tier") in TIERS
    ]
    left, right = st.columns(2)
    source = left.selectbox(
        "Data source", ["Illustrative demo", "This session's submissions"],
        index=1 if submitted else 0, key="oa-dashboard-source",
    )
    rows = example_audits() if source == "Illustrative demo" else submitted
    sites = sorted({audit["site"] for audit in rows})
    site = right.selectbox("Site / installation", [None, *sites],
                           format_func=lambda name: name or "All sites")
    rows = [audit for audit in rows if site is None or audit["site"] == site]
    if source == "Illustrative demo":
        st.caption("Fictional examples showing how the KPIs work.")
    elif not rows:
        st.info("Submit an Assurance Template in this session to see its results here.")

    counts = measure(rows)
    volume, quality, critical, action = st.columns(4)
    volume.metric("Audits and reviews", counts["audits"])
    quality.metric("Question conformance", conformance(counts))
    quality.caption(f'{counts["yes"]} Yes / {counts["applicable"]} Yes or No answers')
    critical.metric("BAR 1 findings", counts["BAR 1"])
    critical.caption("Critical control failures recorded")
    action.metric("Actions raised", counts["actions"])
    action.caption("Actions recorded on No responses")

    st.subheader("Results by assurance tier")
    summary = []
    for tier, (name, _) in TIERS.items():
        subset = measure([audit for audit in rows if audit["metadata"]["assurance_tier"] == tier])
        summary.append({
            "Assurance tier": f"{tier} · {name}",
            "Audits / reviews": subset["audits"],
            "Conformance": conformance(subset),
            "BAR 1": subset["BAR 1"],
            "BAR 2": subset["BAR 2"],
            "BAR 3": subset["BAR 3"],
            "Actions raised": subset["actions"],
            "Decisions recorded": str(subset["decisions"]) if tier == 3 else "—",
        })
    st.dataframe(summary, hide_index=True)
    st.caption("Conformance excludes N/A. Findings are counted per question. Actions raised measures actions recorded at submission.")
