from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

try:
    from app.nav_pages.ui_components import (
        COLORS,
        _load_page_state,
        _prepare_fdi_analysis,
        _render_metadata_expander,
        _render_sector_share_chart,
        render_chart_with_insight,
        render_footer_credit,
        render_insight_box,
        render_metric_with_context,
        render_navigation_suggestions,
        render_page_header,
        render_section_divider,
    )
    from app.sections import filter_by_locked_type
    from app.shared import format_currency
    from app.theme import CHART_SEQUENCE, apply_global_styles, get_theme_colors
except ModuleNotFoundError:
    from nav_pages.ui_components import (
        COLORS,
        _load_page_state,
        _prepare_fdi_analysis,
        _render_metadata_expander,
        _render_sector_share_chart,
        render_chart_with_insight,
        render_footer_credit,
        render_insight_box,
        render_metric_with_context,
        render_navigation_suggestions,
        render_page_header,
        render_section_divider,
    )
    from sections import filter_by_locked_type
    from shared import format_currency
    from theme import CHART_SEQUENCE, apply_global_styles, get_theme_colors

try:
    from src.report_data import get_fdi_report_regions, get_region_coords
except ModuleNotFoundError:
    repo_root = Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from src.report_data import get_fdi_report_regions, get_region_coords

FDI_REGION_COORDS = get_region_coords()


def _render_locked_fdi_page_header(
    *,
    page_title: str,
    page_key: str,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    apply_global_styles()

    research_questions = {
        "overview": "How large is the Chinese FDI portfolio, how has it changed over time, and which sectors dominate?",
        "spatial": "How is Chinese FDI CAPEX distributed across Indonesian regions, and how much lacks location detail?",
        "trends": "Which sectors attract most Chinese FDI, and how have commitments shifted over time?",
        "top_deals": "Which individual Chinese FDI deals are largest, and how concentrated are commitments among them?",
        "impact_friction": "How complete is the FDI dataset across key analytical fields, and where are the largest gaps?",
    }

    render_page_header(
        title=page_title,
        research_question=research_questions.get(page_key),
    )

    projects, filtered, quality_report, _ = _load_page_state(show_finance_type=False)
    if projects.empty:
        st.warning("No processed dataset detected. Add source files to `data/raw`, then run `make etl`.")
        return projects, pd.DataFrame(), quality_report

    locked_frame = filter_by_locked_type(filtered, "FDI")
    return projects, locked_frame, quality_report


def render_fdi_overview_page() -> None:
    projects, locked_frame, quality_report = _render_locked_fdi_page_header(
        page_title="FDI - Overview",
        page_key="overview",
    )
    if projects.empty:
        _render_metadata_expander("overview", projects, locked_frame, quality_report)
        return

    if locked_frame.empty:
        st.info("No FDI records match the current sidebar filters.")
        _render_metadata_expander("overview", projects, locked_frame, quality_report)
        return

    analysis = _prepare_fdi_analysis(locked_frame)
    total_projects = len(analysis)
    committed_total = analysis["committed_usd_num"].sum(min_count=1)
    median_committed = analysis["committed_usd_num"].median()

    sector_summary = (
        analysis.groupby("sector_clean", as_index=False)["committed_usd_num"]
        .sum(min_count=1)
        .dropna(subset=["committed_usd_num"])
        .sort_values("committed_usd_num", ascending=False)
    )

    if not sector_summary.empty:
        top_sector = sector_summary.iloc[0]
        top_share = (top_sector["committed_usd_num"] / committed_total * 100) if committed_total else 0
        render_insight_box(
            (
                f"{total_projects:,} FDI deals are tracked with {format_currency(committed_total)} in"
                f" commitments (nominal USD); {top_sector['sector_clean']} is the largest sector at {top_share:.0f}%"
                " of observed CAPEX."
            ),
            "key",
        )

    year_values = analysis["year_num"].dropna().astype(int)
    year_range = "N/A"
    if not year_values.empty:
        year_range = f"{int(year_values.min())} - {int(year_values.max())}"

    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
    with metric_col1:
        render_metric_with_context(
            label="Total FDI Projects",
            value=f"{total_projects:,}",
            interpretation="Distinct FDI entries under current filters.",
        )
    with metric_col2:
        render_metric_with_context(
            label="Committed CAPEX",
            value=format_currency(committed_total),
            interpretation="Total committed value (nominal USD, CGIT).",
        )
    with metric_col3:
        render_metric_with_context(
            label="Median Deal Size",
            value=format_currency(median_committed) if pd.notna(median_committed) else "N/A",
            interpretation="Middle value among project-level commitments (nominal USD).",
        )
    with metric_col4:
        render_metric_with_context(
            label="Active Year Range",
            value=year_range,
            interpretation="Earliest to latest year represented.",
        )

    render_section_divider("Time Pattern")

    yearly_count = (
        analysis.dropna(subset=["year_num"])
        .groupby("year_num", as_index=False)
        .size()
        .rename(columns={"size": "projects"})
        .sort_values("year_num")
    )
    yearly_committed = (
        analysis.dropna(subset=["year_num"])
        .groupby("year_num", as_index=False)["committed_usd_num"]
        .sum(min_count=1)
        .dropna(subset=["committed_usd_num"])
        .sort_values("year_num")
    )

    if yearly_count.empty:
        st.info("Year values are unavailable for FDI project counts.")
    else:
        yearly_count["year_num"] = yearly_count["year_num"].astype(int)
        count_fig = px.bar(
            yearly_count,
            x="year_num",
            y="projects",
            labels={"year_num": "Year", "projects": "Projects"},
            color_discrete_sequence=[COLORS["chart_primary"]],
        )
        render_chart_with_insight(
            count_fig,
            title="Yearly Project Count",
            insight="Shows when Chinese FDI project entries are most concentrated.",
        )

    if yearly_committed.empty:
        st.info("Committed CAPEX values are unavailable for yearly trend analysis.")
    else:
        yearly_committed["year_num"] = yearly_committed["year_num"].astype(int)
        committed_fig = px.area(
            yearly_committed,
            x="year_num",
            y="committed_usd_num",
            labels={"year_num": "Year", "committed_usd_num": "Committed USD (Nominal)"},
            color_discrete_sequence=[COLORS["chart_secondary"]],
        )
        render_chart_with_insight(
            committed_fig,
            title="Yearly Committed CAPEX",
            insight="Highlights surges or slowdowns in annual commitment volume (nominal USD).",
        )

    render_section_divider("Sector Composition")

    if sector_summary.empty:
        st.info("Sector labels or committed values are unavailable.")
    else:
        top_sector_chart = sector_summary.head(10)
        sector_fig = px.bar(
            top_sector_chart,
            x="sector_clean",
            y="committed_usd_num",
            labels={"sector_clean": "Sector", "committed_usd_num": "Committed USD (Nominal)"},
            color="sector_clean",
            color_discrete_sequence=CHART_SEQUENCE,
        )
        sector_fig.update_layout(showlegend=False)
        sector_fig.update_xaxes(tickangle=-35)

        render_chart_with_insight(
            sector_fig,
            title="Top 10 Sectors by CAPEX",
            insight="Compares sectoral concentration in Chinese FDI commitments.",
        )

    render_navigation_suggestions(
        [
            {
                "page": "FDI / Regional Distribution",
                "reason": "See where capital is geographically concentrated.",
            },
            {
                "page": "FDI / Trends and Sectors",
                "reason": "Inspect year-by-year and sector-by-sector changes.",
            },
            {
                "page": "FDI / Top Deals",
                "reason": "Review the largest individual commitments.",
            },
        ]
    )

    render_footer_credit(compact=True)
    _render_metadata_expander("overview", projects, locked_frame, quality_report)


def render_fdi_trends_and_sectors_page() -> None:
    projects, locked_frame, quality_report = _render_locked_fdi_page_header(
        page_title="FDI - Trends and Sectors",
        page_key="trends",
    )
    if projects.empty:
        _render_metadata_expander("trends", projects, locked_frame, quality_report)
        return

    if locked_frame.empty:
        st.info("No FDI records match the current sidebar filters.")
        _render_metadata_expander("trends", projects, locked_frame, quality_report)
        return

    analysis = _prepare_fdi_analysis(locked_frame)

    yearly = (
        analysis.dropna(subset=["year_num"])
        .groupby("year_num", as_index=False)[["committed_usd_num", "disbursed_usd_num"]]
        .sum(min_count=1)
        .sort_values("year_num")
    )
    yearly_count = (
        analysis.dropna(subset=["year_num"])
        .groupby("year_num", as_index=False)
        .size()
        .rename(columns={"size": "projects"})
        .sort_values("year_num")
    )

    top_sector_committed = (
        analysis.groupby("sector_clean", as_index=False)["committed_usd_num"]
        .sum(min_count=1)
        .dropna(subset=["committed_usd_num"])
        .sort_values("committed_usd_num", ascending=False)
        .head(15)
    )

    top_sector_count = (
        analysis.groupby("sector_clean", dropna=False)
        .size()
        .reset_index(name="projects")
        .sort_values("projects", ascending=False)
        .head(15)
    )

    if not top_sector_committed.empty and len(top_sector_committed) >= 3:
        total_committed = top_sector_committed["committed_usd_num"].sum(min_count=1)
        top3_share = (
            top_sector_committed.head(3)["committed_usd_num"].sum(min_count=1) / total_committed * 100
            if total_committed
            else 0
        )
        trend_note = f"Top three sectors represent {top3_share:.0f}% of committed CAPEX in this view."
    else:
        trend_note = "Use this page to compare sector concentration with year-by-year movement."

    render_insight_box(trend_note, "key")

    render_section_divider("Temporal Trends")

    if yearly.empty:
        st.info("Year values are unavailable for temporal trend charts.")
    else:
        value_vars = ["committed_usd_num"]
        if yearly["disbursed_usd_num"].notna().any():
            value_vars.append("disbursed_usd_num")

        yearly_melted = yearly.melt(
            id_vars="year_num",
            value_vars=value_vars,
            var_name="series",
            value_name="usd",
        )
        yearly_melted["series"] = yearly_melted["series"].map(
            {
                "committed_usd_num": "Committed",
                "disbursed_usd_num": "Disbursed",
            }
        )
        time_fig = px.line(
            yearly_melted,
            x="year_num",
            y="usd",
            color="series",
            markers=True,
            labels={"year_num": "Year", "usd": "Nominal USD", "series": ""},
            color_discrete_map={
                "Committed": COLORS["chart_primary"],
                "Disbursed": COLORS["chart_secondary"],
            },
        )
        render_chart_with_insight(
            time_fig,
            title="FDI Commitments Over Time",
            insight="Tracks annual FDI commitment volume (nominal USD).",
            legend_horizontal=True,
        )

    if yearly_count.empty:
        st.info("No year data available for project-count trend.")
    else:
        yearly_count["year_num"] = yearly_count["year_num"].astype(int)
        volume_fig = px.bar(
            yearly_count,
            x="year_num",
            y="projects",
            labels={"year_num": "Year", "projects": "Projects"},
            color_discrete_sequence=[COLORS["chart_tertiary"]],
        )
        render_chart_with_insight(
            volume_fig,
            title="Project Volume by Year",
            insight="Tracks when new FDI entries are most active.",
        )

    render_section_divider("Sector Dynamics")

    sector_left, sector_right = st.columns([1, 1])
    with sector_left:
        sector_count_fig = px.bar(
            top_sector_count.sort_values("projects"),
            x="projects",
            y="sector_clean",
            orientation="h",
            labels={"projects": "Projects", "sector_clean": "Sector"},
            color_discrete_sequence=[COLORS["chart_primary"]],
        )
        render_chart_with_insight(
            sector_count_fig,
            title="Top Sectors by Project Count",
            insight="Shows which sectors host the largest number of Chinese FDI projects.",
        )

    with sector_right:
        if top_sector_committed.empty:
            st.info("Committed CAPEX values are unavailable for sector ranking.")
        else:
            sector_committed_fig = px.bar(
                top_sector_committed.sort_values("committed_usd_num"),
                x="committed_usd_num",
                y="sector_clean",
                orientation="h",
                labels={"committed_usd_num": "Committed USD (Nominal)", "sector_clean": "Sector"},
                color_discrete_sequence=[COLORS["chart_secondary"]],
            )
            render_chart_with_insight(
                sector_committed_fig,
                title="Top Sectors by Committed CAPEX",
                insight="Captures capital intensity even when project counts are lower.",
            )

    if not top_sector_committed.empty:
        _render_sector_share_chart(
            top_sector_committed,
            title="Sector Share of Committed CAPEX",
            insight="Makes concentration and diversification patterns easy to compare.",
        )

    status_non_null_pct = float(
        (
            analysis["status"].astype("string").str.strip().replace({"": pd.NA}).notna().mean() * 100
        ).round(1)
    )
    if status_non_null_pct >= 40:
        status_counts = (
            analysis["status"]
            .astype("string")
            .fillna("Unknown")
            .str.strip()
            .replace({"": "Unknown"})
            .value_counts(dropna=False)
            .rename_axis("status")
            .reset_index(name="projects")
        )
        status_fig = px.bar(
            status_counts.sort_values("projects"),
            x="projects",
            y="status",
            orientation="h",
            labels={"projects": "Projects", "status": "Status"},
            color_discrete_sequence=[COLORS["chart_quaternary"]],
        )
        render_chart_with_insight(
            status_fig,
            title="Status Mix",
            insight="Useful for tracking pipeline health and execution risk.",
        )

    render_navigation_suggestions(
        [
            {
                "page": "FDI / Overview",
                "reason": "Return to high-level portfolio summary.",
            },
            {
                "page": "FDI / Regional Distribution",
                "reason": "Connect sector shifts with geographic concentration.",
            },
            {
                "page": "FDI / Top Deals",
                "reason": "Inspect project-level concentration driving trends.",
            },
        ]
    )

    render_footer_credit(compact=True)
    _render_metadata_expander("trends", projects, locked_frame, quality_report)


def render_fdi_top_deals_page() -> None:
    projects, locked_frame, quality_report = _render_locked_fdi_page_header(
        page_title="FDI - Top Deals",
        page_key="top_deals",
    )
    if projects.empty:
        _render_metadata_expander("top_deals", projects, locked_frame, quality_report)
        return

    if locked_frame.empty:
        st.info("No FDI records match the current filters.")
        _render_metadata_expander("top_deals", projects, locked_frame, quality_report)
        return

    analysis = _prepare_fdi_analysis(locked_frame)
    committed_values = analysis["committed_usd_num"].dropna()

    if committed_values.empty:
        st.info("Committed CAPEX values are unavailable for deal distribution analysis.")
    else:
        distribution_fig = px.histogram(
            committed_values,
            nbins=30,
            labels={"value": "Committed CAPEX (Nominal USD)"},
            color_discrete_sequence=[COLORS["chart_primary"]],
        )
        distribution_fig.update_layout(xaxis_title="Committed CAPEX (Nominal USD)", yaxis_title="Projects")
        render_chart_with_insight(
            distribution_fig,
            title="Committed CAPEX Distribution",
            insight="Shows whether capital is spread across many deals or concentrated in a few large ones.",
        )

    table_columns = ["project_name", "year", "sector", "province", "status", "committed_usd"]
    if "source_file" in analysis.columns:
        table_columns.append("source_file")

    top_deals = analysis.loc[:, table_columns].copy()
    top_deals["committed_usd_num"] = analysis["committed_usd_num"]
    top_deals = top_deals.sort_values("committed_usd_num", ascending=False).head(20)

    total_top20 = top_deals["committed_usd_num"].sum(min_count=1)
    total_all = analysis["committed_usd_num"].sum(min_count=1)
    top20_share = (total_top20 / total_all * 100) if total_all else 0

    render_insight_box(
        (
            f"Top 20 deals account for {format_currency(total_top20)} "
            f"({top20_share:.0f}% of visible committed CAPEX, nominal USD)."
        ),
        "key",
    )

    top_deals = top_deals.drop(columns=["committed_usd_num"])
    top_deals["committed_usd"] = pd.to_numeric(top_deals["committed_usd"], errors="coerce").apply(
        format_currency
    )

    st.markdown("### Top 20 Projects by Committed CAPEX")
    st.dataframe(top_deals, width="stretch", hide_index=True)

    with st.expander("How to read this table", expanded=False):
        st.markdown(
            """
            - **Committed CAPEX** shows project scale (nominal USD).
            - **Sector** indicates investment priority.
            - **Province** shows location targeting when reported.
            - **Status** gives implementation stage context.
            """
        )

    render_navigation_suggestions(
        [
            {
                "page": "FDI / Trends and Sectors",
                "reason": "See whether these large deals drive sector-level shifts.",
            },
            {
                "page": "FDI / Regional Distribution",
                "reason": "Track where the largest commitments are concentrated.",
            },
        ]
    )

    render_footer_credit(compact=True)
    _render_metadata_expander("top_deals", projects, locked_frame, quality_report)


def render_fdi_data_coverage_page() -> None:
    projects, locked_frame, quality_report = _render_locked_fdi_page_header(
        page_title="FDI - Data Coverage",
        page_key="impact_friction",
    )
    if projects.empty:
        _render_metadata_expander("impact_friction", projects, locked_frame, quality_report)
        return

    if locked_frame.empty:
        st.info("No FDI records match the current filters.")
        _render_metadata_expander("impact_friction", projects, locked_frame, quality_report)
        return

    st.markdown(
        """
        This page shows field completion levels for FDI records. It helps you identify where
        data quality supports strong analysis and where interpretation needs caution.
        """
    )

    key_fields = [
        "project_id",
        "project_name",
        "year",
        "sector",
        "committed_usd",
        "province",
        "latitude",
        "longitude",
        "approval_date",
        "disbursed_usd",
        "status",
    ]

    rows: list[dict[str, Any]] = []
    total = len(locked_frame)
    for field in key_fields:
        if field in locked_frame.columns:
            series = locked_frame[field]
            if pd.api.types.is_numeric_dtype(series) or pd.api.types.is_datetime64_any_dtype(series):
                non_null_mask = series.notna()
            else:
                non_null_mask = series.astype("string").str.strip().replace({"": pd.NA}).notna()
            non_null_count = int(non_null_mask.sum())
        else:
            non_null_count = 0

        missing_count = total - non_null_count
        non_null_pct = (non_null_count / total * 100) if total else 0.0
        rows.append(
            {
                "field": field,
                "non_null_pct": round(non_null_pct, 1),
                "missing_pct": round(100 - non_null_pct, 1),
                "non_null_count": non_null_count,
                "missing_count": missing_count,
            }
        )

    coverage = pd.DataFrame(rows).sort_values("missing_pct", ascending=False).reset_index(drop=True)

    low_coverage_fields = coverage[coverage["non_null_pct"] < 50]["field"].tolist()
    if low_coverage_fields:
        render_insight_box(
            (
                "Largest data gaps are in "
                f"{', '.join(low_coverage_fields[:3])}. Use extra caution when interpreting related visuals."
            ),
            "warning",
        )
    else:
        render_insight_box(
            "Most core fields have strong coverage in the current filter scope.",
            "positive",
        )

    completion_fig = px.bar(
        coverage.sort_values("non_null_pct", ascending=True),
        x="non_null_pct",
        y="field",
        orientation="h",
        labels={"non_null_pct": "Completion (%)", "field": "Field"},
        color_discrete_sequence=[COLORS["chart_primary"]],
    )
    render_chart_with_insight(
        completion_fig,
        title="Field Completion Rates",
        insight="Fields near 100% are more reliable for comparison across projects.",
    )

    st.markdown("### Underlying Coverage Table")
    st.dataframe(coverage, width="stretch", hide_index=True)

    render_navigation_suggestions(
        [
            {
                "page": "FDI / Overview",
                "reason": "Return to portfolio findings with data quality context in mind.",
            },
            {
                "page": "FDI / Regional Distribution",
                "reason": "See how location completeness may affect geographic interpretation.",
            },
        ]
    )

    render_footer_credit(compact=True)
    _render_metadata_expander("impact_friction", projects, locked_frame, quality_report)


def render_fdi_region_distribution_page() -> None:
    projects, locked_frame, quality_report = _render_locked_fdi_page_header(
        page_title="FDI - Regional Distribution",
        page_key="spatial",
    )
    if projects.empty:
        _render_metadata_expander("spatial", projects, locked_frame, quality_report)
        return

    if locked_frame.empty:
        st.info(
            "No FDI records match current filters. Regional distribution below uses the cited report dataset."
        )

    df = pd.DataFrame(get_fdi_report_regions())

    total_china = df["china_capex_2024usd_b"].sum(min_count=1)
    not_spec = df.loc[df["region"] == "Not Specified", "china_capex_2024usd_b"].sum(min_count=1)

    specified_df = df[df["region"] != "Not Specified"].copy()
    top_region = specified_df.loc[specified_df["china_capex_2024usd_b"].idxmax()]
    specified_total = specified_df["china_capex_2024usd_b"].sum(min_count=1)
    top_region_share = (top_region["china_capex_2024usd_b"] / specified_total * 100) if specified_total else 0
    not_spec_share = (not_spec / total_china * 100) if total_china else 0

    render_insight_box(
        (
            f"{top_region['region']} leads with ${top_region['china_capex_2024usd_b']:.1f}B "
            f"({top_region_share:.0f}% of specified locations), while {not_spec_share:.0f}% "
            "of CAPEX is not geographically specified."
        ),
        "key",
    )

    st.markdown("### Regional Portfolio Summary")
    st.caption(
        "Source: AidData et al. (June 2025), 'Balancing Risk and Reward: Who benefits from China's investments in Indonesia?' (constant 2024 USD, billions)."
    )
    c1, c2, c3 = st.columns(3)
    c1.metric("Total China CAPEX", f"${total_china:,.2f}B", help="Constant 2024 USD, billions (AidData et al. 2025 report)")
    c2.metric("Location Not Specified", f"${not_spec:,.2f}B")
    c3.metric("Share Not Specified", f"{not_spec_share:,.1f}%")

    st.divider()

    include_unspecified = st.toggle(
        "Include 'Not Specified' in charts",
        value=False,
        key="fdi_region_include_unspecified",
    )

    plot_df = df.copy()
    if not include_unspecified:
        plot_df = plot_df[plot_df["region"] != "Not Specified"].copy()
    plot_df = plot_df.sort_values("china_capex_2024usd_b", ascending=False)

    bar_fig = px.bar(
        plot_df,
        x="region",
        y="china_capex_2024usd_b",
        text=plot_df["china_capex_2024usd_b"].map(lambda value: f"${value:.1f}B"),
        labels={"china_capex_2024usd_b": "China CAPEX (Billion 2024 USD)", "region": "Region"},
        color="region",
        color_discrete_sequence=CHART_SEQUENCE,
    )
    bar_fig.update_layout(showlegend=False)
    bar_fig.update_xaxes(tickangle=-20)
    bar_fig.update_traces(textposition="outside")

    render_chart_with_insight(
        bar_fig,
        title="Chinese FDI CAPEX by Region",
        insight="Compare absolute commitment size across Indonesian regional groupings (constant 2024 USD).",
    )

    map_df = plot_df.copy()
    map_df["lat"] = map_df["region"].map(lambda value: FDI_REGION_COORDS.get(value, (None, None))[0])
    map_df["lon"] = map_df["region"].map(lambda value: FDI_REGION_COORDS.get(value, (None, None))[1])
    map_df = map_df.dropna(subset=["lat", "lon"])

    if map_df.empty:
        st.info("Map coordinates are unavailable for selected regions.")
    else:
        regional_map = px.scatter_geo(
            map_df,
            lat="lat",
            lon="lon",
            size="china_capex_2024usd_b",
            color="region",
            hover_name="region",
            hover_data={
                "china_capex_2024usd_b": ":.2f",
                "all_source_capex_2024usd_b": ":.2f",
                "lat": False,
                "lon": False,
            },
            labels={
                "china_capex_2024usd_b": "China CAPEX ($B)",
                "all_source_capex_2024usd_b": "All-source CAPEX ($B)",
            },
            color_discrete_sequence=CHART_SEQUENCE,
            projection="natural earth",
        )
        regional_map.update_geos(
            fitbounds="locations",
            visible=False,
            showcountries=True,
            countrycolor=get_theme_colors()["geo_country_border"],
            lataxis_range=[-12, 8],
            lonaxis_range=[94, 142],
        )
        render_chart_with_insight(
            regional_map,
            title="Interactive Map: Chinese FDI by Region",
            insight="Bubble size reflects China CAPEX by region (constant 2024 USD, billions).",
        )

    render_section_divider("Underlying Regional Table")

    show_context = st.toggle(
        "Compare with all-source FDI",
        value=False,
        key="fdi_region_show_context",
    )

    if not show_context:
        display_df = df[["region", "included_provinces", "china_capex_2024usd_b"]].copy()
        display_df.columns = ["Region", "Provinces", "China CAPEX ($B, 2024 USD)"]
    else:
        df2 = df.copy()
        df2["china_share_of_all_sources"] = (
            df2["china_capex_2024usd_b"] / df2["all_source_capex_2024usd_b"]
        )
        display_df = df2[
            [
                "region",
                "included_provinces",
                "china_capex_2024usd_b",
                "all_source_capex_2024usd_b",
                "china_share_of_all_sources",
            ]
        ].copy()
        display_df.columns = [
            "Region",
            "Provinces",
            "China CAPEX ($B)",
            "All Sources CAPEX ($B)",
            "China Share",
        ]

    st.dataframe(display_df, width="stretch", hide_index=True)

    render_navigation_suggestions(
        [
            {
                "page": "FDI / Trends and Sectors",
                "reason": "Connect regional concentration with year-by-year sector changes.",
            },
            {
                "page": "FDI / Top Deals",
                "reason": "See which major projects drive regional totals.",
            },
        ]
    )

    render_footer_credit(compact=True)
    _render_metadata_expander("spatial", projects, locked_frame, quality_report)
