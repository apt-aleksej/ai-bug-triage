import streamlit as st
from src.llm_analyzer import analyze_bug
from src.vector_store import find_similar_bugs, add_bug, load_store

# 1. Wide layout for single-screen display
st.set_page_config(
    page_title="AI Bug Triage & Duplicate Detection",
    page_icon="🐞",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# 2. Compact spacing so all elements fit on a single screen
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 1rem;
            padding-left: 2rem;
            padding-right: 2rem;
        }
        h1 { font-size: 1.8rem !important; margin-bottom: 0.2rem !important; }
        h2, h3 { font-size: 1.15rem !important; margin-top: 0.4rem !important; margin-bottom: 0.3rem !important; }
        p, li { font-size: 0.9rem !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🐞 AI Bug Triage & Duplicate Detection")

# 3. Two-column layout: input on the left, results on the right
col_left, col_right = st.columns([1, 1.35], gap="large")

with col_left:
    st.subheader("New Bug Report")
    title = st.text_input(
        "Bug Title",
        placeholder="e.g., App crashes with MemoryError when exporting large PDF report",
    )
    description = st.text_area(
        "Description & Stack Trace",
        height=240,
        placeholder="Paste steps to reproduce and error logs here...",
    )
    analyze_btn = st.button(
        "🚀 Analyze & Check Duplicates",
        type="primary",
        use_container_width=True,
    )

with col_right:
    if analyze_btn:
        if not title.strip() or not description.strip():
            st.warning("Please enter both a bug title and description.")
        else:
            with st.spinner("Analyzing bug and searching duplicates..."):
                try:
                    full_text = f"{title}\n\n{description}"
                    analysis = analyze_bug(description=full_text)
                    duplicates = find_similar_bugs(full_text, top_k=3)
                    st.session_state["last_result"] = (
                        analysis,
                        duplicates,
                        title,
                        description,
                    )
                except Exception as e:
                    st.error(f"Error during analysis: {e}")

    if "last_result" in st.session_state:
        analysis, duplicates, saved_title, saved_desc = st.session_state["last_result"]

        # Top row: key triage metrics in one line
        m1, m2, m3 = st.columns(3)
        m1.metric("Severity", getattr(analysis, "severity", "N/A"))
        m2.metric("Category", getattr(analysis, "category", "N/A"))
        m3.metric("Suggested Owner", getattr(analysis, "suggested_owner", "N/A"))

        # Compact analysis details
        st.markdown(f"**Summary:** {getattr(analysis, 'summary', '')}")
        st.markdown(
            f"**Root Cause Hypothesis:** {getattr(analysis, 'root_cause_hypothesis', '')}"
        )

        with st.expander("📝 Reproduction Steps & Rationale", expanded=False):
            rationale = getattr(analysis, "severity_rationale", "")
            if rationale:
                st.markdown(f"**Rationale:** {rationale}")
            steps = getattr(analysis, "reproduction_steps", [])
            if steps:
                st.markdown("**Draft Reproduction Steps:**")
                for i, step in enumerate(steps, 1):
                    st.markdown(f"{i}. {step}")

        # Duplicate table (pure Markdown to avoid pandas dependency conflicts)
        st.subheader("🔍 Potential Duplicates")
        if duplicates:
            rows = ["| ID | Title | Similarity | Status |", "|---|---|---|---|"]
            for dup in duplicates:
                if isinstance(dup, tuple) and len(dup) == 2:
                    item, score = dup
                else:
                    item = dup
                    score = item.get("score", item.get("similarity", 0.0))

                score_pct = f"{score * 100:.1f}%"
                badge = (
                    "🔴 High"
                    if score >= 0.8
                    else ("🟡 Medium" if score >= 0.65 else "🟢 Low")
                )
                bug_id = item.get("id", "N/A")
                bug_title = item.get("title", item.get("summary", "Untitled"))
                rows.append(f"| `{bug_id}` | {bug_title} | **{score_pct}** | {badge} |")
            st.markdown("\n".join(rows))
        else:
            st.info("No similar bugs found in the local store.")

        if st.button("💾 Save Ticket to Local Store", use_container_width=True):
            try:
                store = load_store()
                existing_nums = [
                    int(item["id"].split("-")[1])
                    for item in store
                    if item.get("id", "").startswith("BUG-")
                    and item["id"].split("-")[1].isdigit()
                ]
                next_num = max(existing_nums, default=100) + 1
                new_id = f"BUG-{next_num}"

                add_bug(
                    bug_id=new_id,
                    title=saved_title,
                    description=saved_desc,
                    category=getattr(analysis, "category", "General"),
                    severity=getattr(analysis, "severity", "Medium"),
                )
                st.success(f"Saved as `{new_id}`!")
            except Exception as e:
                st.error(f"Could not save ticket: {e}")
    else:
        st.info(
            "Enter a bug report on the left and click **Analyze & Check Duplicates** "
            "to see structured triage results and similar tickets here."
        )