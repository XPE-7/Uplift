"""Generate and download a PDF report for a selected experiment."""

import streamlit as st

from analysis.funnel.funnel_analysis import FunnelAnalyzer
from analysis.reports.pdf_generator import generate_experiment_report
from analysis.statistical.bayesian import run_bayesian_test
from analysis.statistical.frequentist import run_frequentist_test
from dashboard.components.charts import confidence_interval_chart, posterior_density_chart
from dashboard.components.styles import configure_page, page_header
from dashboard.data_access import experiment_counts, get_connection, list_experiments

configure_page("uplift - reports")
page_header("Reports", "Generate a self-contained PDF - methodology, results, charts, and a recommendation.")

experiment = st.selectbox("experiment", list_experiments())

if st.button("Generate report"):
    with st.spinner("running the full analysis pipeline for this experiment..."):
        counts = experiment_counts(experiment)
        freq_result = run_frequentist_test(**counts)
        bayes_result = run_bayesian_test(**counts)

        con = get_connection()
        funnel_df = FunnelAnalyzer(con).funnel_summary()

        ci_fig = confidence_interval_chart(freq_result.ci_lower, freq_result.ci_upper, freq_result.absolute_uplift)
        posterior_fig = posterior_density_chart(bayes_result.control_posterior, bayes_result.treatment_posterior)

        try:
            pdf_bytes = generate_experiment_report(
                experiment_id=experiment,
                freq_result=freq_result,
                bayes_result=bayes_result,
                funnel_df=funnel_df,
                ci_fig=ci_fig,
                posterior_fig=posterior_fig,
            )
        except OSError as exc:
            st.error(
                "PDF generation needs WeasyPrint's system libraries (GTK3 on Windows), which aren't "
                f"installed on this machine. Everything else in the app works fine without it.\n\n{exc}"
            )
        else:
            st.success("Report generated.")
            st.download_button(
                "Download PDF",
                data=pdf_bytes,
                file_name=f"uplift_report_{experiment}.pdf",
                mime="application/pdf",
            )
