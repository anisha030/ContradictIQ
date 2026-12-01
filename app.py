"""ContradictIQ Streamlit application entry point."""
import streamlit as st
from config import APP_NAME, NAV_ITEMS, ROOT, TAGLINE
from utils.logger import get_logger
from visualization import dashboard

log = get_logger(__name__)
st.set_page_config(
    page_title=f"{APP_NAME} · {TAGLINE}",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)
dashboard.init_state()

legacy_pages = {
    "Analyse Documents": "My Documents",
    "Results & Evidence": "Findings",
    "Document Comparisons": "Findings",
    "Reports & History": "Reports",
}
pending_page = st.session_state.pop("pending_page", None)
if pending_page:
    pending_page = legacy_pages.get(pending_page, pending_page)
if pending_page in NAV_ITEMS:
    st.session_state["page"] = pending_page
else:
    st.session_state["page"] = legacy_pages.get(
        st.session_state.get("page"), st.session_state.get("page"),
    )
if st.session_state.get("page") not in NAV_ITEMS:
    st.session_state["page"] = "Home"
st.session_state.setdefault("page", "Home")

css = (ROOT / "assets" / "styles.css").read_text(encoding="utf-8")
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

with st.sidebar:
    st.markdown(
        '<div class="brand-name">Contradict<span>IQ</span></div>'
        '<div class="brand-tag">Document Consistency &amp; Verification System</div>',
        unsafe_allow_html=True,
    )

    if st.button("Start new analysis", key="sidebar_new_analysis_btn", use_container_width=True):
        dashboard.start_new_analysis()
        st.rerun()

    st.markdown('<div class="nav-caption">WORKSPACE</div>', unsafe_allow_html=True)
    selected = st.radio(
        "Navigate",
        NAV_ITEMS,
        key="page",
        label_visibility="collapsed",
        format_func=lambda x: {
            "Home": "Home",
            "My Documents": "My Documents",
            "Findings": "Findings",
            "Table Analysis": "Table Analysis",
            "Ask ContradictIQ": "Ask ContradictIQ",
            "Review & Correct": "Review & Correct",
            "Reports": "Reports",
            "Settings": "Settings",
        }.get(x, x),
    )

routes = {
    "Home": dashboard.render_home,
    "My Documents": dashboard.render_analyze,
    "Findings": dashboard.render_results,
    "Table Analysis": dashboard.render_tables,
    "Review & Correct": dashboard.render_fix_document,
    "Ask ContradictIQ": dashboard.render_ask,
    "Reports": dashboard.render_reports,
    "Settings": dashboard.render_settings,
}

try:
    routes[selected]()
except Exception as exc:
    log.exception("Page rendering failed: %s", selected)
    st.error(f"This page could not be displayed. Details: {exc}")
