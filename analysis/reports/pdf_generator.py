"""Turns one experiment's results into a downloadable PDF - frequentist and
bayesian summary, funnel breakdown, and the CI/posterior charts baked in as
static PNGs. WeasyPrint renders plain HTML, it can't execute the interactive
JS the dashboard's plotly charts use, so those get rasterized via kaleido first.
"""

import base64
from datetime import datetime
from pathlib import Path

import jinja2

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
_env = jinja2.Environment(loader=jinja2.FileSystemLoader(TEMPLATE_DIR))


def _fig_to_base64_png(fig) -> str:
    png_bytes = fig.to_image(format="png", width=900, height=380, scale=2)
    return base64.b64encode(png_bytes).decode("ascii")


def generate_experiment_report(experiment_id: str, freq_result, bayes_result, funnel_df, ci_fig, posterior_fig) -> bytes:
    # imported lazily - weasyprint needs GTK3 on the system (not pip-installable
    # on windows), so this stays optional rather than breaking every import of
    # this module - and, by extension, the whole reports page - on machines
    # that don't have it set up yet
    from weasyprint import HTML

    template = _env.get_template("experiment_report.html")
    html_str = template.render(
        experiment_id=experiment_id,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
        freq=freq_result,
        bayes=bayes_result,
        funnel_rows=funnel_df.to_dict("records"),
        ci_chart_b64=_fig_to_base64_png(ci_fig),
        posterior_chart_b64=_fig_to_base64_png(posterior_fig),
    )
    return HTML(string=html_str).write_pdf()
