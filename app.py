import re
from datetime import datetime
import pandas as pd
import streamlit as st
from database import get_connection, init_db

st.set_page_config(
    page_title="NIRVANA — AI-Powered Digital Healthcare Ecosystem",
    page_icon="🩺",
    layout="wide",
)

init_db()

STOP_WORDS = {
    "and", "the", "for", "with", "after", "from", "have", "has", "had",
    "was", "are", "that", "this", "days", "day", "week", "mild", "low", "new",
}

DISCLAIMER_TEXT = (
    "Educational Prototype Notice: All pre-loaded profiles and records are fictional synthetic examples. "
    "NIRVANA organizes personal records and computes keyword overlap only—it does not diagnose conditions, "
    "prescribe treatments, or replace professional medical care."
)


def extract_keywords(text: str) -> set[str]:
    tokens = re.sub(r"[^a-z0-9\s]", " ", text.lower()).split()
    return {t for t in tokens if len(t) > 2 and t not in STOP_WORDS}


def compute_overlap_score(history_text: str, symptom_text: str) -> tuple[float, list[str]]:
    k_hist = extract_keywords(history_text)
    k_symp = extract_keywords(symptom_text)
    if not k_symp:
        return 0.0, []
    matched = sorted(k_hist.intersection(k_symp))
    score = len(matched) / max(1, len(k_symp))
    return score, matched


# --- Sidebar: Active Demonstration Profile ---
conn = get_connection()
patients_df = pd.read_sql_query("SELECT * FROM Patient", conn)

st.sidebar.title("NIRVANA")
st.sidebar.caption("Personal Health Record & Symptom Lookup Prototype")

selected_name = st.sidebar.selectbox(
    "Active Synthetic Profile",
    patients_df["display_name"].tolist(),
)
active_patient = patients_df[patients_df["display_name"] == selected_name].iloc[0]
patient_id = active_patient["patient_id"]

with st.sidebar.expander("+ Create Synthetic Profile"):
    with st.form("new_profile_form", clear_on_submit=True):
        new_name = st.text_input("Fictional Display Name *")
        new_age = st.text_input("Age Group", value="Adult (25-35)")
        new_blood = st.text_input("Blood Group", value="Unknown")
        new_bio = st.text_input("Profile Note", value="Synthetic demonstration profile.")
        submitted_prof = st.form_submit_button("Create Profile")
        if submitted_prof:
            if not new_name.strip():
                st.error("Display name is required.")
            else:
                new_id = f"PAT-SYN-{len(patients_df) + 1:03d}"
                label = new_name.strip() if "Synthetic" in new_name else f"{new_name.strip()} (Synthetic)"
                conn.execute(
                    "INSERT INTO Patient VALUES (?, ?, ?, ?, ?, ?)",
                    (new_id, label, new_age.strip() or "Unknown", new_blood.strip() or "Unknown", new_bio.strip(), datetime.now().strftime("%Y-%m-%d %H:%M")),
                )
                conn.commit()
                st.rerun()

# --- Header & Persistent Non-Diagnostic Banner ---
st.warning(DISCLAIMER_TEXT)

col_head, col_meta = st.columns([3, 1])
with col_head:
    st.subheader(f"{active_patient['display_name']}  •  `{patient_id}`")
    st.caption(active_patient["bio"])
with col_meta:
    st.markdown(f"**Age Group:** {active_patient['age_group']}")
    st.markdown(f"**Blood Group:** {active_patient['blood_group']}")

# --- Load Patient Records ---
history_df = pd.read_sql_query(
    "SELECT * FROM MedicalHistory WHERE patient_id = ? ORDER BY CASE WHEN event_date = 'Unknown' THEN 1 ELSE 0 END, event_date DESC",
    conn,
    params=(patient_id,),
)
symptom_df = pd.read_sql_query(
    "SELECT * FROM SymptomLog WHERE patient_id = ? ORDER BY symptom_id DESC",
    conn,
    params=(patient_id,),
)

# --- KPI Row ---
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total History Records", len(history_df))
k2.metric("Allergy Entries", int((history_df["category"] == "Allergy").sum()))
k3.metric("Prescriptions & Reports", int(history_df["category"].isin(["Prescription", "Report"]).sum()))
k4.metric("Saved Symptom Logs", len(symptom_df))

# --- Main Tabs ---
tab_overview, tab_records, tab_symptoms = st.tabs(
    ["Dashboard Overview", "Medical History & Records", "Symptom Checker & Insights"]
)

with tab_overview:
    left_col, right_col = st.columns([2, 1])
    with left_col:
        st.markdown("#### Chronological Health Timeline")
        if history_df.empty:
            st.info("No records stored for this profile yet.")
        else:
            st.dataframe(
                history_df[["event_date", "category", "title", "status", "description"]],
                use_container_width=True,
                hide_index=True,
            )
    with right_col:
        st.markdown("#### Allergy Watchlist")
        allergies_df = history_df[history_df["category"] == "Allergy"]
        if allergies_df.empty:
            st.info("No allergies logged.")
        else:
            for _, row in allergies_df.iterrows():
                st.error(f"**{row['title']}** ({row['status']})\n\n{row['description']}")

        st.markdown("---")
        st.container(border=True).caption("+ Reserved Module Slot")

with tab_records:
    st.markdown("#### Add New Medical History Entry")
    with st.form("add_record_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        rec_category = c1.selectbox("Category *", ["Condition", "Prescription", "Report", "Allergy"])
        rec_status = c2.selectbox("Status", ["Verified by User", "Needs Confirmation", "Historical"])
        unknown_date = c3.checkbox("Mark Date as Unknown")

        rec_title = st.text_input("Title / Medicine / Substance *")
        rec_date = st.date_input("Event Date", disabled=unknown_date)
        rec_desc = st.text_area("Description / User Notes *")

        if st.form_submit_button("Save Record"):
            if not rec_title.strip() or not rec_desc.strip():
                st.error("Both Title and Description are required.")
            else:
                date_str = "Unknown" if unknown_date else str(rec_date)
                conn.execute(
                    """
                    INSERT INTO MedicalHistory (patient_id, category, title, description, event_date, status)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (patient_id, rec_category, rec_title.strip(), rec_desc.strip(), date_str, rec_status),
                )
                conn.commit()
                st.success("Record added.")
                st.rerun()

    st.markdown("#### Search & Filter Stored Records")
    f1, f2 = st.columns([2, 1])
    search_query = f1.text_input("Search keywords in title or description")
    cat_filter = f2.selectbox("Filter by Category", ["All", "Condition", "Prescription", "Report", "Allergy"])

    filtered_df = history_df.copy()
    if cat_filter != "All":
        filtered_df = filtered_df[filtered_df["category"] == cat_filter]
    if search_query.strip():
        q = search_query.strip().lower()
        filtered_df = filtered_df[
            filtered_df["title"].str.lower().str.contains(q)
            | filtered_df["description"].str.lower().str.contains(q)
        ]

    st.dataframe(
        filtered_df[["history_id", "event_date", "category", "title", "status", "description"]],
        use_container_width=True,
        hide_index=True,
    )

with tab_symptoms:
    col_in, col_out = st.columns([1, 1.3], gap="large")

    with col_in:
        st.markdown("#### Symptom Entry")
        with st.form("symptom_lookup_form"):
            symp_text = st.text_area(
                "Describe your symptoms *",
                placeholder="e.g., Sneezing, itchy eyes, and nasal congestion",
            )
            s1, s2 = st.columns(2)
            symp_duration = s1.text_input("Duration", value="Unknown")
            symp_severity = s2.selectbox("Self-Reported Severity", ["Mild", "Moderate", "Severe / Urgent"])
            symp_notes = st.text_input("Optional Notes")
            save_to_log = st.checkbox("Save this symptom entry to SymptomLog", value=True)
            analyze_btn = st.form_submit_button("Retrieve Related History")

    with col_out:
        st.markdown("#### History-Aware Information Output")
        if analyze_btn:
            if not symp_text.strip():
                st.error("Please enter a symptom description before running lookup.")
            else:
                if save_to_log:
                    conn.execute(
                        """
                        INSERT INTO SymptomLog (patient_id, symptom_text, start_date, duration, severity, notes)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            patient_id,
                            symp_text.strip(),
                            datetime.now().strftime("%Y-%m-%d"),
                            symp_duration.strip() or "Unknown",
                            symp_severity,
                            symp_notes.strip(),
                        ),
                    )
                    conn.commit()

                # Section 1: User Facts & Keyword Overlap
                st.info(
                    f"**Section 1 — User-Entered Facts**\n\n"
                    f"**Symptom:** {symp_text.strip()}  \n"
                    f"**Duration:** {symp_duration.strip() or 'Unknown'} | **Severity:** {symp_severity}"
                )

                matches = []
                for _, row in history_df.iterrows():
                    combined = f"{row['title']} {row['description']} {row['category']}"
                    score, words = compute_overlap_score(combined, symp_text)
                    if words:
                        matches.append((score, words, row))

                matches.sort(key=lambda x: x[0], reverse=True)

                if matches:
                    for score, words, row in matches:
                        st.success(
                            f"**[{row['category']}] {row['title']}** (`{row['event_date']}`)  \n"
                            f"{row['description']}  \n"
                            f"*Keyword Overlap Score S(h, s): {score:.0%} — Matched terms: {', '.join(words)}*"
                        )
                else:
                    st.write("No direct keyword overlap found in stored records.")

                # Section 2: General Non-Diagnostic Guidance
                with st.container(border=True):
                    st.markdown("**Section 2 — General Informational Guidance (Not a Diagnosis)**")
                    if symp_severity == "Severe / Urgent":
                        st.markdown("- Because severity is marked **Severe / Urgent**, seek prompt in-person medical evaluation.")
                    st.markdown("- Share this structured symptom log and matched past entries during a doctor consultation.")
                    st.markdown("- Keep noting symptom duration, triggers, and any allergy flags marked *Needs Confirmation*.")
                    st.caption("Keyword overlap reflects text similarity only, not clinical probability.")
        else:
            st.caption("Submit a symptom on the left to view matched personal records and general preparation notes.")

conn.close()