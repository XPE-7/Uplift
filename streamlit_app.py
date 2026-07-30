"""Thin entrypoint for Streamlit Community Cloud, which defaults to looking
for a streamlit_app.py at the repo root.

Streamlit's multipage nav discovers pages/ relative to whichever script
`streamlit run` was actually pointed at - so running through this file
instead of dashboard/app.py directly would leave it looking for a pages/
folder at the repo root, which doesn't exist (it's dashboard/pages/). On
Streamlit Cloud, set "Main file path" to dashboard/app.py directly so the
real pages/ folder gets found. This file exists for the tools and habits
that expect a root-level entrypoint, and it still works for a single-page
run - it just won't show the sidebar nav.
"""

import runpy

runpy.run_path("dashboard/app.py", run_name="__main__")
