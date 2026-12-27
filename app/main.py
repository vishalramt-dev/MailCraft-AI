import os
import re
import html
from urllib.parse import urlparse

import pandas as pd
import streamlit as st

from workflow import run_workflow
from portfolio import Portfolio

PORTFOLIO_DIR = "company_portfolios"


def get_company_id(name):
    return re.sub(r"[^a-z0-9_]", "_", name.lower().strip()).strip("_")


def load_css():
    st.markdown("""
    <style>
    .block-container {max-width: 920px; padding-top: 3.5rem;}
    .hero {background: #14213D; border-radius: 14px; overflow: hidden; margin-bottom: 18px;}
    .hero-body {padding: 28px 32px;}
    .hero h1 {color: #fff; font-family: Georgia, serif; font-size: 2.6rem; margin: 0; padding: 0;}
    .hero p {color: #D6DEF2; margin: 8px 0 0;}
    .airmail {height: 8px; background: repeating-linear-gradient(135deg,
        #D7263D 0 16px, #fff 16px 24px, #1F4FD8 24px 40px, #fff 40px 48px);}
    .steps {display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 22px;}
    .stage {flex: 1; min-width: 150px; padding: 10px 14px; border-radius: 8px;
        border: 1px solid #8894AD66; font-weight: 600; font-size: .9rem;}
    .stage.done {border-color: #1E8E5A; color: #1E8E5A;}
    .stage.now {background: #1F4FD8; border-color: #1F4FD8; color: #fff;}
    .skill {display: inline-block; border: 1px solid #1F4FD8; color: #1F4FD8;
        padding: 4px 12px; border-radius: 20px; margin: 0 6px 6px 0; font-size: .85rem;}
    div[data-testid="stMetric"] {border: 1px solid #8894AD55; border-radius: 10px; padding: 14px;}
    .stButton button, .stDownloadButton button {min-height: 46px; font-weight: 600;}
    textarea {line-height: 1.6 !important;}
    button[kind="primary"], button[data-testid="stBaseButton-primary"] {
        background: #1F4FD8 !important; border-color: #1F4FD8 !important;}
    button[kind="primary"] *, button[data-testid="stBaseButton-primary"] * {
        color: #fff !important;}
    .stButton button:focus-visible, .stDownloadButton button:focus-visible {
        outline: 3px solid #F2A900; outline-offset: 2px;}
    @media (max-width: 600px) {
        .hero-body {padding: 20px;}
        .hero h1 {font-size: 2rem;}
    }
    </style>
    """, unsafe_allow_html=True)


def show_steps(current):
    names = ["Add portfolio", "Add job posting", "Review email"]
    items = ""
    for i, name in enumerate(names):
        state = "done" if i < current else "now" if i == current else ""
        mark = "✓" if i < current else str(i + 1)
        items += f'<div class="stage {state}">{mark}. {name}</div>'
    st.markdown(f'<div class="steps">{items}</div>', unsafe_allow_html=True)


def clear_results():
    for key in ("last_result", "result_company", "email_editor"):
        st.session_state.pop(key, None)


def save_portfolio(file_path, company_name, data):
    """Index the new CSV. Restore the old file if indexing fails."""
    old = None
    if os.path.isfile(file_path):
        with open(file_path, "rb") as f:
            old = f.read()
    try:
        with open(file_path, "wb") as f:
            f.write(data)
        portfolio = Portfolio(file_path, company_name)
        portfolio.load_portfolio()
    except Exception:
        if old is None:
            os.remove(file_path)
        else:
            with open(file_path, "wb") as f:
                f.write(old)
        raise


def portfolio_sidebar():
    """Return (company_name, company_id, ready)."""
    with st.sidebar:
        st.header("Your company")
        company_name = st.text_input(
            "Company name", placeholder="TechNova", key="company_name"
        ).strip()
        company_id = get_company_id(company_name)

        if not company_name:
            st.info("Enter your company name to begin.")
            return "", "", False
        if not company_id:
            st.error("Use at least one English letter or number in the name.")
            return company_name, "", False

        file_path = os.path.join(PORTFOLIO_DIR, f"{company_id}.csv")
        uploaded = st.file_uploader(
            "Project portfolio (CSV)", type=["csv"], key=f"upload_{company_id}"
        )

        if uploaded is not None:
            try:
                preview = pd.read_csv(uploaded)
            except Exception as e:
                st.error(f"This CSV could not be read: {e}")
            else:
                st.dataframe(preview.head(5), hide_index=True)
                st.caption(f"{len(preview)} rows found")
                if preview.empty:
                    st.error("Add at least one project row, then upload again.")
                elif st.button("Save portfolio", type="primary",
                               use_container_width=True):
                    try:
                        with st.spinner("Indexing projects..."):
                            save_portfolio(file_path, company_name,
                                           uploaded.getvalue())
                        clear_results()
                        st.success("Portfolio saved")
                    except Exception as e:
                        st.error(f"Portfolio could not be saved: {e}")

        ready = False
        if os.path.isfile(file_path):
            try:
                count = Portfolio(file_path, company_name).collection.count()
                ready = count > 0
                if ready:
                    st.success(f"Portfolio ready: {count} projects indexed")
                else:
                    st.warning("No projects indexed yet. Upload the CSV and save it.")
            except Exception as e:
                st.error(f"Could not open the portfolio: {e}")

    return company_name, company_id, ready


def job_input(company_name, company_id):
    method = st.radio(
        "How do you want to add the job?",
        ["Job URL", "Paste description"],
        horizontal=True,
    )
    url, description = "", ""
    if method == "Job URL":
        url = st.text_input(
            "Job posting URL",
            placeholder="https://company.com/jobs/python-developer",
        ).strip()
    else:
        description = st.text_area(
            "Job description", height=220,
            placeholder="Paste the full job posting here",
        ).strip()

    if not st.button("Generate email", type="primary", use_container_width=True):
        return

    if method == "Job URL":
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            st.error("Enter a full link starting with http:// or https://")
            return
    elif not description:
        st.error("Paste a job description first.")
        return

    clear_results()
    try:
        with st.spinner("Reading the job and matching your projects..."):
            result = run_workflow(url, description, company_name)
        if not isinstance(result, dict):
            raise ValueError("The workflow returned no result.")
    except Exception as e:
        st.error(f"Could not generate the email: {e}")
        if method == "Job URL":
            st.info("Some sites block automated reading. Try pasting the description.")
        return

    st.session_state["last_result"] = result
    st.session_state["result_company"] = company_id
    st.session_state["email_editor"] = str(result.get("email") or "")
    if result.get("email"):
        job = result.get("job") or {}
        st.session_state.setdefault("history", []).insert(0, {
            "company_id": company_id,
            "title": f"{job.get('role') or 'Role'} at "
                     f"{job.get('company_name') or 'unknown company'}",
            "email": str(result["email"]),
        })


def show_results(result):
    job = result.get("job") or {}
    st.divider()
    email_tab, job_tab, projects_tab = st.tabs(
        ["Email", "Job details", "Matched projects"]
    )

    with email_tab:
        if not result.get("email"):
            st.warning("No email was returned. Try generating again.")
        else:
            # Warn when the draft failed the quality checks
            if not result.get("approved"):
                st.warning("This draft did not pass the quality checks. "
                           "Verify every claim before sending.")
            email = st.text_area("Edit before sending", height=380,
                                 key="email_editor")
            st.caption(f"{len(email.split())} words")
            st.download_button(
                "Download email", data=email, file_name="cold_email.txt",
                mime="text/plain", use_container_width=True,
            )
            with st.expander("Copy to clipboard"):
                st.caption("Use the copy icon at the top right of the box.")
                st.code(email, language=None, wrap_lines=True)
            evaluation = result.get("evaluation")
            if isinstance(evaluation, dict):
                if evaluation.get("total_score") is not None:
                    st.metric("Score of the generated draft",
                              f"{evaluation['total_score']}/50")
                # Show each of the five scores
                for key in ("relevance", "personalization", "factual_accuracy",
                            "conciseness", "professional_tone"):
                    label = key.replace("_", " ").title()
                    st.write(f"{label}: {evaluation.get(key, 0)}/10")
                suggestions = evaluation.get("suggestions") or []
                if isinstance(suggestions, str):
                    suggestions = [suggestions]
                for suggestion in suggestions:
                    st.write(f"- {suggestion}")

    with job_tab:
        columns = st.columns(3)
        for column, (label, field) in zip(columns, (
                ("Company", "company_name"), ("Role", "role"),
                ("Experience", "experience"))):
            column.metric(label, str(job.get(field) or "Not specified"))
        skills = job.get("skills") or []
        if isinstance(skills, str):
            skills = [s.strip() for s in skills.split(",") if s.strip()]
        st.subheader("Required skills")
        if skills:
            st.markdown("".join(
                f'<span class="skill">{html.escape(str(s))}</span>' for s in skills
            ), unsafe_allow_html=True)
        else:
            st.info("No skills were found in this posting.")
        # Compare job skills with the technologies of the selected projects
        if skills:
            tech = {t.strip().lower()
                    for p in result.get("retrieved_projects") or []
                    if isinstance(p, dict)
                    for t in str(p.get("techstack", "")).split(",")}
            matched = [str(s) for s in skills if str(s).strip().lower() in tech]
            missing = [str(s) for s in skills if str(s) not in matched]
            st.write("✅ Matched: " + (", ".join(matched) or "None"))
            st.write("❌ Not found: " + (", ".join(missing) or "None"))
        with st.expander("Full job description"):
            st.write(job.get("description") or "Not available")

    with projects_tab:
        projects = result.get("retrieved_projects") or []
        if not projects:
            st.warning("No matching projects were found.")
        for project in projects:
            if not isinstance(project, dict):
                st.write(project)
                continue
            with st.container(border=True):
                st.markdown(f"**{project.get('project') or 'Untitled project'}**")
                st.caption(f"Technologies: {project.get('techstack') or 'Not provided'}")
                st.write(project.get("description") or "No description provided.")


def main():
    st.set_page_config(page_title="MailCraft AI", page_icon="📧", layout="centered")
    load_css()
    os.makedirs(PORTFOLIO_DIR, exist_ok=True)

    st.markdown(
        '<div class="hero"><div class="airmail"></div><div class="hero-body">'
        '<h1>MailCraft AI</h1><p>Cold emails written around the job posting '
        'and your own project work.</p></div></div>',
        unsafe_allow_html=True,
    )
    steps = st.empty()  # filled last, so it reflects this run

    company_name, company_id, ready = portfolio_sidebar()
    with st.sidebar:
        with st.expander("How it works"):
            st.write("1. Your project CSV is indexed.\n"
                     "2. The job posting is analysed.\n"
                     "3. Relevant projects are retrieved.\n"
                     "4. An email is drafted from both.")

    history_box = st.sidebar.empty()  # filled after generation

    has_result = False
    if ready:
        job_input(company_name, company_id)
        has_result = (st.session_state.get("result_company") == company_id
                      and "last_result" in st.session_state)
        if has_result:
            show_results(st.session_state["last_result"])
    else:
        st.info("Set up your company portfolio in the sidebar to start. "
                "On a phone, open it with the arrow at the top left.")

    past = [h for h in st.session_state.get("history", [])
            if h["company_id"] == company_id]
    if past:
        with history_box.container():
            st.subheader("Recent emails")
            for i, item in enumerate(past[:5]):
                st.download_button(item["title"], data=item["email"],
                                   file_name=f"cold_email_{i + 1}.txt",
                                   key=f"history_{i}", use_container_width=True)

    with steps.container():
        show_steps(3 if has_result else 1 if ready else 0)


if __name__ == "__main__":
    main()