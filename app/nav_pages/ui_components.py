from __future__ import annotations

import html
from collections.abc import Callable
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

try:
    from app.shared import (
        apply_global_filters,
        format_currency,
        load_data_quality_cached,
        load_projects_cached,
        render_data_quality_panel,
        render_global_sidebar_filters,
        render_trust_metadata_strip,
    )
    from app.theme import (
        QUALITATIVE_SEQUENCE,
        THEME_COLORS,
        apply_standard_chart_layout,
        get_plotly_chart_config,
    )
except ModuleNotFoundError:
    from shared import (
        apply_global_filters,
        format_currency,
        load_data_quality_cached,
        load_projects_cached,
        render_data_quality_panel,
        render_global_sidebar_filters,
        render_trust_metadata_strip,
    )
    from theme import (
        QUALITATIVE_SEQUENCE,
        THEME_COLORS,
        apply_standard_chart_layout,
        get_plotly_chart_config,
    )

SectionRenderer = Callable[[pd.DataFrame], None]
COLORS = THEME_COLORS

PAGE_TARGET_BY_LABEL = {
    "Development Finance / Overview": "nav_pages/df_overview.py",
    "Development Finance / Spatial Explorer": "nav_pages/df_spatial_explorer.py",
    "Development Finance / Trends & Sectors": "nav_pages/df_trends_and_sectors.py",
    "Development Finance / Finance and Delivery": "nav_pages/df_finance_and_delivery.py",
    "Development Finance / Impact and Friction": "nav_pages/df_impact_and_friction.py",
    "FDI / Overview": "nav_pages/fdi_overview.py",
    "FDI / Regional Distribution": "nav_pages/fdi_region_page.py",
    "FDI / Trends and Sectors": "nav_pages/fdi_spatial_explorer.py",
    "FDI / Top Deals": "nav_pages/fdi_finance_and_delivery.py",
}


def _apply_standard_chart_layout(fig: go.Figure, *, legend_horizontal: bool = False) -> None:
    apply_standard_chart_layout(fig, legend_horizontal=legend_horizontal)


def render_page_header(
    title: str,
    research_question: str | None = None,
    context: str | None = None,
    show_breadcrumb: bool = True,
) -> None:
    if show_breadcrumb:
        parts = title.split(" - ")
        if len(parts) == 2:
            section, page = parts
            st.markdown(
                (
                    "<small class='theme-breadcrumb'>"
                    f"{html.escape(section)} / <strong>{html.escape(page)}</strong>"
                    "</small>"
                ),
                unsafe_allow_html=True,
            )

    st.title(title)

    if research_question:
        st.markdown(
            (
                "<div class='theme-question-box'>"
                f"{html.escape(research_question)}"
                "</div>"
            ),
            unsafe_allow_html=True,
        )

    if context:
        st.caption(context)


def render_insight_box(insight: str, insight_type: str = "key") -> None:
    variants = {
        "key": ("theme-insight-key", "Insight"),
        "warning": ("theme-insight-warning", "Watchout"),
        "positive": ("theme-insight-positive", "Signal"),
        "neutral": ("theme-insight-neutral", "Context"),
    }
    css_class, label = variants.get(insight_type, variants["neutral"])

    st.markdown(
        (
            f"<div class='theme-insight-box {css_class}'>"
            f"<strong>{html.escape(label)}:</strong> {html.escape(insight)}"
            "</div>"
        ),
        unsafe_allow_html=True,
    )


def render_metric_with_context(
    label: str,
    value: str,
    delta: str | None = None,
    interpretation: str | None = None,
    help_text: str | None = None,
) -> None:
    st.metric(label, value, delta=delta, help=help_text)
    if interpretation:
        st.caption(interpretation)


def render_chart_with_insight(
    fig: go.Figure,
    title: str,
    insight: str | None = None,
    methodology: str | None = None,
    *,
    legend_horizontal: bool = False,
) -> None:
    _apply_standard_chart_layout(fig, legend_horizontal=legend_horizontal)
    st.subheader(title)

    if insight:
        st.markdown(f"**What to notice:** {insight}")

    st.plotly_chart(fig, width="stretch", config=get_plotly_chart_config())

    if methodology:
        with st.expander("Methodology", expanded=False):
            st.caption(methodology)


def render_section_divider(title: str | None = None) -> None:
    if title:
        st.markdown(f"### {title}")
    st.divider()


def render_navigation_suggestions(suggestions: list[dict[str, str]]) -> None:
    if not suggestions:
        return

    st.markdown("**Continue exploring:**")
    column_count = 1 if len(suggestions) == 1 else 2
    for start in range(0, len(suggestions), column_count):
        cols = st.columns(column_count)
        row_items = suggestions[start : start + column_count]

        for i, suggestion in enumerate(row_items):
            page_label = str(suggestion.get("page", "")).strip()
            reason = str(suggestion.get("reason", "")).strip()
            target = str(suggestion.get("target", "")).strip() or PAGE_TARGET_BY_LABEL.get(page_label)

            label_parts = [part.strip() for part in page_label.split("/", maxsplit=1)]
            nav_group = label_parts[0] if len(label_parts) == 2 else ""
            nav_leaf = label_parts[-1] if label_parts else page_label

            with cols[i]:
                if nav_group:
                    st.markdown(
                        f"<p class='theme-nav-cta-meta'>{html.escape(nav_group)}</p>",
                        unsafe_allow_html=True,
                    )
                if target:
                    st.page_link(
                        target,
                        label=f"{nav_leaf}  ›",
                        use_container_width=True,
                    )
                else:
                    st.markdown(
                        (
                            "<div class='theme-nav-card'>"
                            f"<div class='theme-nav-card__title'>{html.escape(nav_leaf)}</div>"
                            "</div>"
                        ),
                        unsafe_allow_html=True,
                    )
                if reason:
                    st.markdown(
                        f"<p class='theme-nav-cta-reason'>{html.escape(reason)}</p>",
                        unsafe_allow_html=True,
                    )


def render_footer_credit(*, compact: bool = False) -> None:
    padding = "1rem 0" if compact else "2rem 0"
    st.markdown(
        (
            "<div class='theme-footer-credit' style='padding:"
            f"{padding};'>"
            "Designed and maintained by "
            "<a href='https://faizkrisnadi.com' target='_blank' "
            "style='text-decoration:none; font-weight:600;'>"
            "Faiz Krisnadi"
            "</a>"
            "</div>"
        ),
        unsafe_allow_html=True,
    )


def _render_metadata_expander(
    page_key: str,
    projects: pd.DataFrame,
    filtered: pd.DataFrame,
    quality_report: dict[str, Any],
    *,
    label: str = "🔧 Data Quality & Metadata",
) -> None:
    with st.expander(label, expanded=False):
        render_trust_metadata_strip(page_key, projects, filtered, quality_report)
        render_data_quality_panel(projects, quality_report)


def _load_page_state(
    show_finance_type: bool,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any], dict[str, list[Any]]]:
    projects = load_projects_cached()
    quality_report = load_data_quality_cached()
    filters = render_global_sidebar_filters(projects, show_finance_type=show_finance_type)
    filtered = apply_global_filters(projects, filters)
    return projects, filtered, quality_report, filters


def _prepare_fdi_analysis(frame: pd.DataFrame) -> pd.DataFrame:
    analysis = frame.copy()
    analysis["year_num"] = pd.to_numeric(analysis.get("year"), errors="coerce")
    analysis["committed_usd_num"] = pd.to_numeric(analysis.get("committed_usd"), errors="coerce")
    analysis["disbursed_usd_num"] = pd.to_numeric(analysis.get("disbursed_usd"), errors="coerce")
    analysis["sector_clean"] = (
        analysis["sector"].astype("string").fillna("Unknown").str.strip().replace({"": "Unknown"})
    )
    return analysis


def _prepare_sector_share_data(
    sector_frame: pd.DataFrame,
    *,
    top_n: int = 8,
) -> pd.DataFrame:
    share_data = sector_frame[["sector_clean", "committed_usd_num"]].dropna(
        subset=["committed_usd_num"]
    )
    share_data = share_data.sort_values("committed_usd_num", ascending=False).reset_index(drop=True)

    if len(share_data) <= top_n:
        return share_data

    top_rows = share_data.head(top_n).copy()
    other_value = share_data.iloc[top_n:]["committed_usd_num"].sum(min_count=1)
    if pd.notna(other_value) and float(other_value) > 0:
        top_rows = pd.concat(
            [
                top_rows,
                pd.DataFrame(
                    [{"sector_clean": "Other sectors", "committed_usd_num": float(other_value)}]
                ),
            ],
            ignore_index=True,
        )
    return top_rows


def _render_sector_share_chart(
    sector_frame: pd.DataFrame,
    *,
    title: str,
    insight: str,
    top_n: int = 8,
) -> None:
    share_data = _prepare_sector_share_data(sector_frame, top_n=top_n)
    if share_data.empty:
        st.info("Sector-share data is unavailable for the current filters.")
        return

    share_fig = px.pie(
        share_data,
        names="sector_clean",
        values="committed_usd_num",
        hole=0.45,
        color_discrete_sequence=QUALITATIVE_SEQUENCE,
    )
    _apply_standard_chart_layout(share_fig)
    share_fig.update_traces(
        textposition="inside",
        textinfo="percent",
        hovertemplate="%{label}<br>%{percent}<extra></extra>",
    )
    share_fig.update_layout(
        legend={
            "orientation": "h",
            "x": 0.0,
            "xanchor": "left",
            "y": -0.16,
            "yanchor": "top",
            "title": {"text": "Sector"},
        },
        margin={"t": 40, "b": 140, "l": 20, "r": 20},
        height=560,
    )

    st.subheader(title)
    st.markdown(f"**What to notice:** {insight}")
    st.plotly_chart(share_fig, width="stretch", config=get_plotly_chart_config())

    total_value = share_data["committed_usd_num"].sum(min_count=1)
    if pd.isna(total_value) or float(total_value) <= 0:
        return

    breakdown = share_data.copy()
    breakdown["share_pct"] = (breakdown["committed_usd_num"] / total_value) * 100
    breakdown["committed_usd_num"] = breakdown["committed_usd_num"].apply(format_currency)
    breakdown["share_pct"] = breakdown["share_pct"].map(lambda value: f"{value:.1f}%")

    st.markdown("**Sector Share Breakdown**")
    st.dataframe(
        breakdown.rename(
            columns={
                "sector_clean": "Sector",
                "committed_usd_num": "Committed USD",
                "share_pct": "Share",
            }
        ),
        width="stretch",
        hide_index=True,
    )
