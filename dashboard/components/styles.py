"""Design system - one CSS block injected at the top of every page, called
before anything else renders in app.py.

Overrides basically everything Streamlit ships with by default: sidebar
colors, buttons, metric typography, dataframe styling, tabs. The signature
element is the 3px left-edge color bar on experiment result cards, built in
metrics.py - just a border, no badges or colored fills, per the brief.
"""

import streamlit as st

# shared with charts.py - keeping these in one place instead of hardcoding
# hex values in six different files
COLORS = {
    "bg_primary": "#0D1117",
    "bg_card": "#161B27",
    "bg_border": "#1E2D40",
    "accent_primary": "#818CF8",
    "accent_success": "#34D399",
    "accent_danger": "#F87171",
    "accent_warning": "#FBBF24",
    "text_primary": "#E2E8F0",
    "text_secondary": "#94A3B8",
    "text_muted": "#475569",
    # control/treatment pair for charts - indigo is the brand accent, cyan was
    # picked (over the "muted blue" the brief suggests) because it actually
    # clears CVD separation against indigo, muted blues don't
    "control": "#22D3EE",
    "treatment": "#818CF8",
}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Inter:wght@400;500;600&display=swap');

:root {{
    --bg-primary: {COLORS["bg_primary"]};
    --bg-card: {COLORS["bg_card"]};
    --bg-border: {COLORS["bg_border"]};
    --accent-primary: {COLORS["accent_primary"]};
    --accent-success: {COLORS["accent_success"]};
    --accent-danger: {COLORS["accent_danger"]};
    --accent-warning: {COLORS["accent_warning"]};
    --text-primary: {COLORS["text_primary"]};
    --text-secondary: {COLORS["text_secondary"]};
    --text-muted: {COLORS["text_muted"]};
}}

#MainMenu, footer, header {{ visibility: hidden; }}
div[data-testid="stToolbar"] {{ visibility: hidden; }}

html, body, [class*="css"] {{
    font-family: 'Inter', sans-serif;
    color: var(--text-primary);
}}

.stApp {{ background-color: var(--bg-primary); }}

h1, h2, h3, h4, h5, h6 {{
    font-family: 'Space Grotesk', sans-serif !important;
    letter-spacing: -0.01em;
    color: var(--text-primary);
}}

p, span, label, div {{ color: var(--text-primary); }}

section[data-testid="stSidebar"] {{
    background-color: var(--bg-card);
    border-right: 1px solid var(--bg-border);
}}
section[data-testid="stSidebar"] * {{ color: var(--text-primary); }}

.stButton > button, .stDownloadButton > button {{
    background-color: var(--accent-primary);
    color: #0D1117;
    border: none;
    border-radius: 6px;
    font-weight: 600;
    font-family: 'Space Grotesk', sans-serif;
}}
.stButton > button:hover, .stDownloadButton > button:hover {{
    background-color: #6b76e8;
    color: #0D1117;
}}

/* the whole point of this override - metric values read like code, not prose */
div[data-testid="stMetricValue"] {{
    font-family: 'JetBrains Mono', monospace;
    color: var(--text-primary);
}}
div[data-testid="stMetricLabel"] {{
    font-family: 'Inter', sans-serif;
    color: var(--text-secondary);
}}

div[data-testid="stDataFrame"] {{
    background-color: var(--bg-card);
    font-family: 'JetBrains Mono', monospace;
}}

button[data-baseweb="tab"] {{
    font-family: 'Space Grotesk', sans-serif;
    color: var(--text-secondary);
    background-color: transparent;
}}
button[data-baseweb="tab"][aria-selected="true"] {{ color: var(--accent-primary); }}
div[data-baseweb="tab-highlight"] {{ background-color: var(--accent-primary); }}
div[data-baseweb="tab-border"] {{ background-color: var(--bg-border); }}

.uplift-brand {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.15rem;
    font-weight: 600;
    color: var(--text-primary);
    padding: 0.25rem 0 1rem 0;
    border-bottom: 1px solid var(--bg-border);
    margin-bottom: 1rem;
}}
.uplift-brand .arrow {{ color: var(--accent-success); }}

.page-subtitle {{
    color: var(--text-secondary);
    font-size: 0.95rem;
    margin-top: -0.5rem;
}}

/* signature element: 3px left border, nothing else - no badges, no fills */
.result-card {{
    background-color: var(--bg-card);
    border: 1px solid var(--bg-border);
    border-left: 3px solid var(--text-muted);
    border-radius: 4px;
    padding: 0.9rem 1.1rem;
    margin-bottom: 0.6rem;
}}
.result-card.win {{ border-left-color: var(--accent-success); }}
.result-card.loss {{ border-left-color: var(--accent-danger); }}
.result-card.inconclusive {{ border-left-color: var(--accent-warning); }}

.result-card .result-status {{
    font-family: 'Inter', sans-serif;
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    color: var(--text-secondary);
    text-transform: uppercase;
}}
.result-card .result-title {{
    font-family: 'Space Grotesk', sans-serif;
    font-weight: 600;
    font-size: 1.02rem;
    color: var(--text-primary);
    margin-top: 0.1rem;
}}
.result-card .result-subtitle {{
    font-family: 'Inter', sans-serif;
    font-size: 0.85rem;
    color: var(--text-secondary);
}}
.result-card .result-value {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.35rem;
    font-weight: 500;
    margin-top: 0.2rem;
}}

hr {{ border-color: var(--bg-border); }}
</style>
"""


def inject_styles() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def configure_page(page_title: str = "uplift") -> None:
    """Every page script calls this first thing - streamlit's classic pages/
    model runs each page as an independent script, so app.py's setup doesn't
    carry over when someone clicks a different sidebar entry. This has to be
    the first streamlit command in the script (set_page_config's rule).
    """
    st.set_page_config(page_title=page_title, page_icon="↑", layout="wide", initial_sidebar_state="expanded")
    inject_styles()
    with st.sidebar:
        st.markdown('<div class="uplift-brand"><span class="arrow">↑</span> uplift</div>', unsafe_allow_html=True)


def page_header(title: str, description: str) -> None:
    """Every page follows this: title + one-sentence description, thin divider."""
    st.markdown(f"## {title}")
    st.markdown(f'<div class="page-subtitle">{description}</div>', unsafe_allow_html=True)
    st.markdown("<hr/>", unsafe_allow_html=True)
