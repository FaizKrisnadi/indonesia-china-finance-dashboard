from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

try:
    from app.nav_pages.ui_components import (
        COLORS,
        SectionRenderer,
        _load_page_state,
        _prepare_fdi_analysis,
        _render_metadata_expander,
        _render_sector_share_chart,
        render_chart_with_insight,
        render_footer_credit,
        render_insight_box,
        render_navigation_suggestions,
        render_page_header,
        render_section_divider,
    )
    from app.sections import filter_by_locked_type
    from app.theme import apply_global_styles
except ModuleNotFoundError:
    from nav_pages.ui_components import (
        COLORS,
        SectionRenderer,
        _load_page_state,
        _prepare_fdi_analysis,
        _render_metadata_expander,
        _render_sector_share_chart,
        render_chart_with_insight,
        render_footer_credit,
        render_insight_box,
        render_navigation_suggestions,
        render_page_header,
        render_section_divider,
    )
    from sections import filter_by_locked_type
    from theme import apply_global_styles


def render_locked_section_page(
    *,
    page_title: str,
    locked_type: str,
    page_key: str,
    renderer: SectionRenderer,
) -> None:
    apply_global_styles()

    research_questions = {
        "overview": "What is the scale, performance, and provincial footprint of Chinese development finance in Indonesia?",
        "spatial": "Where are development finance projects located, and how complete is the location data?",
        "finance_delivery": "How quickly do projects move from approval to delivery, and where are delays concentrated?",
        "impact_friction": "How does provincial exposure to Chinese development finance relate to implementation friction?",
    }

    render_page_header(
        title=page_title,
        research_question=research_questions.get(page_key),
    )

    projects, filtered, quality_report, _ = _load_page_state(show_finance_type=False)
    if projects.empty:
        st.warning("No processed dataset detected. Add source files to `data/raw`, then run `make etl`.")
        _render_metadata_expander(page_key, projects, filtered, quality_report)
        return

    locked_frame = filter_by_locked_type(filtered, locked_type)
    if locked_frame.empty:
        st.info(f"No {locked_type} records match the current sidebar filters.")
        _render_metadata_expander(page_key, projects, locked_frame, quality_report)
        return

    intro_insights = {
        "overview": "This page summarizes the size, commitment progress, and risk profile of the Development Finance portfolio.",
        "spatial": "Use this page to identify concentration hotspots and where missing coordinates may limit map interpretation.",
        "finance_delivery": "Focus here to see lifecycle bottlenecks, cohort performance, and implementation delays.",
        "impact_friction": "This view helps compare high-exposure provinces against delivery risk indicators.",
    }
    render_insight_box(intro_insights.get(page_key, "Development Finance portfolio view."), "neutral")

    renderer(locked_frame)

    nav_map = {
        "overview": [
            {
                "page": "Development Finance / Spatial Explorer",
                "reason": "See where projects are concentrated geographically.",
            },
            {
                "page": "Development Finance / Trends & Sectors",
                "reason": "Track DF movement over time and sector concentration.",
            },
            {
                "page": "Development Finance / Finance and Delivery",
                "reason": "Track lifecycle stages and approval cohorts.",
            },
        ],
        "spatial": [
            {
                "page": "Development Finance / Overview",
                "reason": "Return to portfolio totals and performance metrics.",
            },
            {
                "page": "Development Finance / Impact and Friction",
                "reason": "Compare exposure with risk outcomes.",
            },
            {
                "page": "Development Finance / Trends & Sectors",
                "reason": "View DF trends and sector mix in a dedicated page.",
            },
        ],
        "finance_delivery": [
            {
                "page": "Development Finance / Overview",
                "reason": "Re-check portfolio-wide baseline indicators.",
            },
            {
                "page": "Development Finance / Impact and Friction",
                "reason": "Link delivery pace to implementation risk.",
            },
        ],
        "impact_friction": [
            {
                "page": "Development Finance / Spatial Explorer",
                "reason": "Map the locations behind high-friction provinces.",
            },
            {
                "page": "Development Finance / Finance and Delivery",
                "reason": "Inspect lifecycle bottlenecks behind risk signals.",
            },
        ],
    }
    render_navigation_suggestions(nav_map.get(page_key, []))
    render_footer_credit(compact=True)
    _render_metadata_expander(page_key, projects, locked_frame, quality_report)


def _render_locked_df_page_header(
    *,
    page_title: str,
    page_key: str,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    apply_global_styles()

    research_questions = {
        "trends": "How have Chinese development finance commitments evolved over time, and which sectors are most prominent?",
    }

    render_page_header(
        title=page_title,
        research_question=research_questions.get(page_key),
    )

    projects, filtered, quality_report, _ = _load_page_state(show_finance_type=False)
    if projects.empty:
        st.warning("No processed dataset detected. Add source files to `data/raw`, then run `make etl`.")
        return projects, pd.DataFrame(), quality_report

    locked_frame = filter_by_locked_type(filtered, "DF")
    return projects, locked_frame, quality_report


def render_df_trends_and_sectors_page() -> None:
    projects, locked_frame, quality_report = _render_locked_df_page_header(
        page_title="Development Finance - Trends and Sectors",
        page_key="trends",
    )
    if projects.empty:
        _render_metadata_expander("trends_df", projects, locked_frame, quality_report)
        return

    if locked_frame.empty:
        st.info("No DF records match the current sidebar filters.")
        _render_metadata_expander("trends_df", projects, locked_frame, quality_report)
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
        trend_note = f"Top three sectors account for {top3_share:.0f}% of DF commitments in this view."
    else:
        trend_note = "Use this page to compare DF sector concentration with year-by-year movement."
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
            title="DF Commitments Over Time",
            insight="Tracks how annual DF commitments (and disbursements where reported) shift over time in nominal USD.",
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
            insight="Shows annual project entry volume in DF data.",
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
            insight="Highlights sectors with the highest project volume.",
        )

    with sector_right:
        if top_sector_committed.empty:
            st.info("Committed values are unavailable for sector ranking.")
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
                title="Top Sectors by Committed Value",
                insight="Compares DF sectors by commitment size (nominal USD).",
            )

    if not top_sector_committed.empty:
        _render_sector_share_chart(
            top_sector_committed,
            title="Sector Share of DF Commitments",
            insight="Shows relative concentration across DF sectors.",
        )

    render_navigation_suggestions(
        [
            {
                "page": "Development Finance / Overview",
                "reason": "Return to portfolio baseline metrics.",
            },
            {
                "page": "Development Finance / Spatial Explorer",
                "reason": "See geographic concentration and regional breakdown.",
            },
            {
                "page": "Development Finance / Finance and Delivery",
                "reason": "Connect trend signals with delivery timelines.",
            },
        ]
    )

    render_footer_credit(compact=True)
    _render_metadata_expander("trends_df", projects, locked_frame, quality_report)
