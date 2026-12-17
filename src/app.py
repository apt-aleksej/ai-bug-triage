import streamlit as st

from src.llm_analyzer import analyze_bug
from src.vector_store import add_bug, find_similar_bugs, load_store, seed_sample_bugs

st.set_page_config(
    page_title="AI Bug Triage & Duplicate Detector",
    page_icon="🐞",
    layout="wide",
)

# Ensure sample bugs are indexed on first run
seed_sample_bugs()

st.title("🐞 AI Bug Triage & Duplicate Detection")
st.caption(
    "Automated defect classification, root-cause hypothesis, and semantic duplicate detection "
    "powered by Gemini API & Cosine Similarity."
)

col_input, col_output = st.columns([1, 1], gap="large")

with col_input:
    st.subheader("New Bug Report")
    description = st.text_area(
        "Bug description",
        height=160,
        placeholder="Describe what happened, expected vs. actual behavior...",
    )
    log_snippet = st.text_area(
        "Logs / Stack trace (optional)",
        height=140,
        placeholder="Paste error logs, HTTP status codes, or traceback...",
    )
    top_k = st.slider("Number of similar tickets to check", min_value=1, max_value=5, value=3)

    analyze_btn = st.button("Analyze & Check Duplicates", type="primary", use_container_width=True)

with col_output:
    st.subheader("Triage Results")

    if analyze_btn:
        if not description.strip():
            st.warning("Please enter a bug description before running analysis.")
        else:
            with st.spinner("Analyzing with Gemini and searching vector store..."):
                try:
                    analysis = analyze_bug(description, log_snippet)
                    similar = find_similar_bugs(description, log_snippet, top_k=top_k)
                    st.session_state["last_analysis"] = analysis
                    st.session_state["last_similar"] = similar
                    st.session_state["last_desc"] = description
                    st.session_state["last_log"] = log_snippet
                except Exception as exc:
                    st.error(f"Error during triage: {exc}")

    if "last_analysis" in st.session_state:
        analysis = st.session_state["last_analysis"]
        similar = st.session_state["last_similar"]

        st.markdown(f"**Summary:** {analysis.summary}")
        m1, m2, m3 = st.columns(3)
        m1.metric("Category", analysis.category)
        m2.metric("Severity", analysis.severity)
        m3.metric("Suggested Owner", analysis.suggested_owner)

        st.markdown(f"**Severity rationale:** {analysis.severity_rationale}")
        st.markdown(f"**Root cause hypothesis:** {analysis.root_cause_hypothesis}")

        with st.expander("Draft reproduction steps", expanded=True):
            steps_md = "\n".join(
                f"{idx}. {step}"
                for idx, step in enumerate(analysis.repro_steps, start=1)
         )
        st.markdown(steps_md)

        st.divider()
        st.subheader("Potential Duplicates")

        if not similar:
            st.info("No bugs indexed yet.")
        else:
            for item in similar:
                score_pct = int(item["similarity"] * 100)
                badge = "🔴 Likely duplicate" if score_pct >= 80 else ("🟡 Related" if score_pct >= 65 else "🟢 Low match")
                st.markdown(
                    f"**{item['id']}** — {item['title']}  \n"
                    f"`{item['category']}` | `{item['severity']}` | Similarity: **{score_pct}%** ({badge})"
                )

        st.divider()
        new_id = st.text_input("Save this ticket to database as ID:", value=f"BUG-{101 + len(load_store())}")
        if st.button("Add Ticket to Local Store"):
            add_bug(
                bug_id=new_id.strip(),
                title=analysis.summary,
                description=st.session_state["last_desc"],
                log=st.session_state["last_log"],
                category=analysis.category,
                severity=analysis.severity,
            )
            st.success(f"Saved {new_id.strip()} to vector store!")

st.divider()
with st.expander(f"View indexed bugs ({len(load_store())} total)"):
    store = load_store()
    for b in store:
        st.markdown(
            f"- **{b['id']}** | `{b['category']}` | `{b['severity']}` — {b['title']}"
        )