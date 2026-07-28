"""Entrypoint - `streamlit run dashboard/app.py`. Sets up the page and hands
straight off to the overview page, which is the real landing content.

Note for anyone poking at this later: streamlit's classic pages/ folder model
runs each page as its own script, so app.py's setup here doesn't carry over
when a user clicks a different sidebar entry - that's why configure_page()
gets called again at the top of every file under pages/, not just here.
"""

import streamlit as st

from dashboard.components.styles import configure_page

configure_page()

st.switch_page("pages/01_overview.py")
