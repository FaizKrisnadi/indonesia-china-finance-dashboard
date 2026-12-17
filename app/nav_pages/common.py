from __future__ import annotations

try:
    from app.nav_pages.df_views import (
        render_df_trends_and_sectors_page,
        render_locked_section_page,
    )
    from app.nav_pages.fdi_views import (
        FDI_REGION_COORDS,
        render_fdi_data_coverage_page,
        render_fdi_overview_page,
        render_fdi_region_distribution_page,
        render_fdi_top_deals_page,
        render_fdi_trends_and_sectors_page,
    )
    from app.nav_pages.home_view import render_home_page
    from app.nav_pages.ui_components import (
        COLORS,
        PAGE_TARGET_BY_LABEL,
        SectionRenderer,
        _apply_standard_chart_layout,
        _load_page_state,
        _prepare_fdi_analysis,
        _prepare_sector_share_data,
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
except ModuleNotFoundError:
    from nav_pages.df_views import (
        render_df_trends_and_sectors_page,
        render_locked_section_page,
    )
    from nav_pages.fdi_views import (
        FDI_REGION_COORDS,
        render_fdi_data_coverage_page,
        render_fdi_overview_page,
        render_fdi_region_distribution_page,
        render_fdi_top_deals_page,
        render_fdi_trends_and_sectors_page,
    )
    from nav_pages.home_view import render_home_page
    from nav_pages.ui_components import (
        COLORS,
        PAGE_TARGET_BY_LABEL,
        SectionRenderer,
        _apply_standard_chart_layout,
        _load_page_state,
        _prepare_fdi_analysis,
        _prepare_sector_share_data,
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

__all__ = [
    "COLORS",
    "FDI_REGION_COORDS",
    "PAGE_TARGET_BY_LABEL",
    "SectionRenderer",
    "_apply_standard_chart_layout",
    "_load_page_state",
    "_prepare_fdi_analysis",
    "_prepare_sector_share_data",
    "_render_metadata_expander",
    "_render_sector_share_chart",
    "render_chart_with_insight",
    "render_df_trends_and_sectors_page",
    "render_fdi_data_coverage_page",
    "render_fdi_overview_page",
    "render_fdi_region_distribution_page",
    "render_fdi_top_deals_page",
    "render_fdi_trends_and_sectors_page",
    "render_footer_credit",
    "render_home_page",
    "render_insight_box",
    "render_locked_section_page",
    "render_metric_with_context",
    "render_navigation_suggestions",
    "render_page_header",
    "render_section_divider",
]
