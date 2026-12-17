from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

try:
    from app.nav_pages.ui_components import (
        COLORS,
        _load_page_state,
        _render_metadata_expander,
        _render_sector_share_chart,
        render_chart_with_insight,
        render_footer_credit,
    )
    from app.shared import (
        format_currency,
        format_pct,
        get_filter_options_from_projects,
        set_filter_values,
    )
    from app.theme import apply_global_styles
except ModuleNotFoundError:
    from nav_pages.ui_components import (
        COLORS,
        _load_page_state,
        _render_metadata_expander,
        _render_sector_share_chart,
        render_chart_with_insight,
        render_footer_credit,
    )
    from shared import (
        format_currency,
        format_pct,
        get_filter_options_from_projects,
        set_filter_values,
    )
    from theme import apply_global_styles

try:
    from src.metrics import (
        add_time_to_implementation_days,
        overall_realization_rate,
        sector_concentration_shares,
    )
except ModuleNotFoundError:
    repo_root = Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from src.metrics import (
        add_time_to_implementation_days,
        overall_realization_rate,
        sector_concentration_shares,
    )


def render_home_page() -> None:
    apply_global_styles()

    st.title("Indonesia-China Finance Dashboard")
    st.markdown(
        """
        This dashboard tracks China-origin Development Finance (DF) and Foreign Direct Investment (FDI)
        inflows into Indonesia, from commitment to delivery, with spatial exposure and implementation risk
        in one view.

        For inquiries, questions, or collaboration opportunities, please reach out at
        **faiz.krisnadi@u.nus.edu**.
        """
    )

    projects, filtered, quality_report, _ = _load_page_state(show_finance_type=True)

    if projects.empty:
        st.warning("No data available. Please check data sources.")
        _render_metadata_expander(
            "home",
            projects,
            filtered,
            quality_report,
            label="🔧 Technical Details",
        )
        return

    options = get_filter_options_from_projects(projects)
    if filtered.empty:
        st.info("No records match current filters. Try adjusting sidebar filters.")

        recovery_col1, recovery_col2, recovery_col3 = st.columns(3)
        if recovery_col1.button("Show all years", key="home_recover_years"):
            set_filter_values("year", options.get("year", []))
            st.rerun()
        if recovery_col2.button("Show all sectors", key="home_recover_sectors"):
            set_filter_values("sector", options.get("sector", []))
            st.rerun()
        if recovery_col3.button("Show both finance types", key="home_recover_types"):
            set_filter_values("finance_type", options.get("finance_type", []))
            st.rerun()

        _render_metadata_expander(
            "home",
            projects,
            filtered,
            quality_report,
            label="🔧 Technical Details",
        )
        return

    finance_series = filtered["finance_type"].astype("string").str.upper()
    total_projects = len(filtered)
    df_count = int(finance_series.eq("DF").sum())
    fdi_count = int(finance_series.eq("FDI").sum())
    committed_total = pd.to_numeric(filtered["committed_usd"], errors="coerce").sum(min_count=1)
    disbursed_total = pd.to_numeric(filtered["disbursed_usd"], errors="coerce").sum(min_count=1)
    realization_rate = overall_realization_rate(filtered)

    implementation_days = add_time_to_implementation_days(filtered)["time_to_implementation_days"]
    median_implementation = pd.to_numeric(implementation_days, errors="coerce").median()

    concentration = sector_concentration_shares(filtered)

    with st.expander("ℹ️ About this dashboard", expanded=False):
        st.markdown(
            """
            This platform converts fragmented records into decision-ready monitoring of Chinese
            capital inflows. It helps users see:

            - Where China-backed projects are concentrated
            - How much capital is committed versus disbursed (when reported)
            - How quickly implementation moves
            - Where delivery frictions may emerge

            **Interpretation note:** Home metrics are portfolio-level summaries of China-linked
            inflows in nominal USD. They support monitoring and comparison, not causal inference.
            """
        )

    with st.expander("📚 How to cite", expanded=False):
        st.markdown(
            """
            If you use this dashboard in research, policy work, or presentations, please cite:

            **Krisnadi, Muhammad Faiz. (2026). _Indonesia-China Finance Dashboard_.**
            Retrieved from [investment.faizkrisnadi.com](https://investment.faizkrisnadi.com)
            (accessed Month Day, Year).

            **BibTeX**
            ```bibtex
            @misc{krisnadi2026indonesiachinafinance,
              author = {Krisnadi, Muhammad Faiz},
              title = {Indonesia-China Finance Dashboard},
              year = {2026},
              howpublished = {\\url{https://investment.faizkrisnadi.com}},
              note = {Accessed: Month Day, Year}
            }
            ```
            """
        )

    st.divider()
    st.markdown("## Portfolio at a Glance")

    insights: list[str] = []
    df_pct = (df_count / total_projects * 100) if total_projects > 0 else 0
    fdi_pct = (fdi_count / total_projects * 100) if total_projects > 0 else 0
    insights.append(
        f"**{total_projects:,} projects tracked**: {df_pct:.0f}% Development Finance, "
        f"{fdi_pct:.0f}% Foreign Direct Investment"
    )

    if pd.notna(committed_total) and committed_total > 0:
        insights.append(
            f"**{format_currency(committed_total)} committed** (nominal USD) across all China-linked projects"
        )

    if realization_rate is not None:
        if realization_rate < 0.5:
            insights.append(
                f"**{format_pct(realization_rate)} realization rate**: significant gap between "
                "commitments and disbursements"
            )
        elif realization_rate >= 0.75:
            insights.append(
                f"**{format_pct(realization_rate)} realization rate**: strong conversion from "
                "commitments to disbursements"
            )
        else:
            insights.append(
                f"**{format_pct(realization_rate)} realization rate**: moderate implementation progress"
            )
    else:
        insights.append(
            "**Disbursements not reported**: AidData GCDF v3.0 and CGIT report commitments without project-level disbursement totals"
        )

    if not concentration.empty:
        top_sector = concentration.iloc[0]
        total_value = concentration["value"].sum(min_count=1)
        top_sector_pct = (top_sector["value"] / total_value * 100) if total_value else 0
        if top_sector_pct > 30:
            insights.append(f"**{top_sector['sector']} leads** with {top_sector_pct:.0f}% of portfolio value")

    for insight in insights:
        st.markdown(f"- {insight}")

    st.divider()
    st.markdown("### Key Metrics")
    col1, col2, col3 = st.columns(3)

    col1.metric("Total Projects", f"{total_projects:,}", help="China-linked projects in Indonesia")
    col2.metric(
        "Committed Capital",
        format_currency(committed_total),
        help="Total committed amounts (nominal USD)",
    )
    col3.metric(
        "Realization Rate",
        format_pct(realization_rate),
        help="Disbursed divided by committed (N/A when disbursements are not reported)",
    )

    with st.expander("Additional Portfolio Metrics", expanded=False):
        sec_col1, sec_col2, sec_col3 = st.columns(3)
        sec_col1.metric("Disbursed Capital", format_currency(disbursed_total))
        sec_col2.metric(
            "Median Time to Implementation",
            f"{median_implementation:,.0f} days" if pd.notna(median_implementation) else "N/A",
        )
        sec_col3.metric("DF / FDI Project Split", f"{df_count:,} / {fdi_count:,}")

    st.divider()
    st.markdown("### Portfolio Trends")

    trend_year = filtered["year"]
    if trend_year.dropna().empty:
        trend_year = pd.to_datetime(filtered["approval_date"], errors="coerce").dt.year

    trend = pd.DataFrame(
        {
            "year": pd.to_numeric(trend_year, errors="coerce"),
            "committed_usd": pd.to_numeric(filtered["committed_usd"], errors="coerce"),
            "disbursed_usd": pd.to_numeric(filtered["disbursed_usd"], errors="coerce"),
        }
    ).dropna(subset=["year"])

    if trend.empty:
        st.info("Year values are unavailable for trend visualization.")
    else:
        yearly = (
            trend.groupby("year", as_index=False)[["committed_usd", "disbursed_usd"]]
            .sum(min_count=1)
            .sort_values("year")
        )
        value_vars = ["committed_usd"]
        if yearly["disbursed_usd"].notna().any():
            value_vars.append("disbursed_usd")

        trend_long = yearly.melt(
            id_vars="year",
            value_vars=value_vars,
            var_name="series",
            value_name="usd",
        )
        trend_long["series"] = trend_long["series"].map(
            {"committed_usd": "Committed", "disbursed_usd": "Disbursed"}
        )

        trend_fig = px.line(
            trend_long,
            x="year",
            y="usd",
            color="series",
            markers=True,
            labels={"year": "Year", "usd": "Amount (Nominal USD)", "series": ""},
            color_discrete_map={
                "Committed": COLORS["chart_primary"],
                "Disbursed": COLORS["chart_secondary"],
            },
        )

        trend_insight = "Track how annual commitments move over time (nominal USD)."
        if len(yearly) >= 2:
            prev_value = yearly.iloc[-2]["committed_usd"]
            curr_value = yearly.iloc[-1]["committed_usd"]
            if pd.notna(prev_value) and prev_value not in (0,):
                change_pct = (curr_value - prev_value) / prev_value * 100
                trend_insight = (
                    f"Committed capital changed by {change_pct:+.0f}% from "
                    f"{int(yearly.iloc[-2]['year'])} to {int(yearly.iloc[-1]['year'])}."
                )

        render_chart_with_insight(
            trend_fig,
            title="Capital Flow Trend",
            insight=trend_insight,
            methodology="Annual totals of committed (and disbursed where reported) values in nominal USD within current filters.",
            legend_horizontal=True,
        )

    if concentration.empty:
        st.info("Sector values are unavailable for this filter selection.")
    else:
        home_share = concentration.rename(
            columns={"sector": "sector_clean", "value": "committed_usd_num"}
        )
        _render_sector_share_chart(
            home_share,
            title="Sector Concentration",
            insight="Highlights which sectors capture the largest share of portfolio value.",
            top_n=6,
        )

    st.divider()
    st.markdown("### Explore by Type")

    nav_col1, nav_col2 = st.columns(2)

    with nav_col1:
        st.markdown(
            """
            <div class='theme-home-card'>
                <h4>Development Finance</h4>
                <p>
                    Explore concessional loans, grants, and official development assistance.
                </p>
                <p><strong>See:</strong> spatial patterns, delivery timelines, and implementation risks.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with nav_col2:
        st.markdown(
            """
            <div class='theme-home-card'>
                <h4>Foreign Direct Investment</h4>
                <p>
                    Analyze commercial FDI commitments from Chinese companies.
                </p>
                <p><strong>See:</strong> regional distribution, top deals, and sector trends.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()
    render_footer_credit(compact=False)

    _render_metadata_expander(
        "home",
        projects,
        filtered,
        quality_report,
        label="🔧 Technical Details",
    )
