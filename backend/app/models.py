# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class HeadingStyleConfig(BaseModel):
    font_size_pt: float = Field(default=14.0, ge=10.0, le=32.0)
    bold: bool = True
    italic: bool = False
    all_caps: bool = False
    align: Literal["left", "center", "right", "justify"] = "left"
    space_before_pt: float = Field(default=10.0, ge=0.0, le=60.0)
    space_after_pt: float = Field(default=6.0, ge=0.0, le=60.0)
    page_break_before: bool = False


class FormatConfig(BaseModel):
    # Page layout
    paper_size: Literal["A4", "Letter"] = "A4"
    margin_top_cm: float = Field(default=2.5, ge=0.5, le=8.0)
    margin_bottom_cm: float = Field(default=2.5, ge=0.5, le=8.0)
    margin_left_cm: float = Field(default=3.0, ge=0.5, le=8.0)
    margin_right_cm: float = Field(default=2.0, ge=0.5, le=8.0)

    # Typography & paragraph
    font_name: str = Field(default="Times New Roman", min_length=1, max_length=64)
    font_size_pt: float = Field(default=13.0, ge=9.0, le=20.0)
    line_spacing: float = Field(default=1.5, ge=1.0, le=3.0)
    alignment: Literal["justify", "left", "center", "right"] = "justify"
    first_line_indent_cm: float = Field(default=1.0, ge=0.0, le=3.5)
    space_before_pt: float = Field(default=0.0, ge=0.0, le=36.0)
    space_after_pt: float = Field(default=6.0, ge=0.0, le=36.0)

    # TOC & Pagination
    enable_toc: bool = True
    toc_depth: int = Field(default=3, ge=1, le=3)
    toc_title: str = Field(default="MỤC LỤC", min_length=1, max_length=80)
    replace_existing_toc: bool = True
    enable_page_numbers: bool = True
    page_number_position: Literal["footer_center", "footer_right", "header_right"] = "footer_center"
    roman_front_matter: bool = True

    # Cover handling
    keep_cover_page: bool = True
    no_page_number_on_cover: bool = True
    cover_end_para_index: Optional[int] = None

    # Smart cleanup switches
    clean_highlight_and_color: bool = True
    clean_extra_blank_lines: bool = True
    clean_tables_fit_margins: bool = True
    clean_figures_and_captions: bool = True

    # Heading details
    h1: HeadingStyleConfig = Field(
        default_factory=lambda: HeadingStyleConfig(
            font_size_pt=14.0,
            bold=True,
            italic=False,
            all_caps=True,
            align="center",
            space_before_pt=6.0,
            space_after_pt=10.0,
            page_break_before=True,
        )
    )
    h2: HeadingStyleConfig = Field(
        default_factory=lambda: HeadingStyleConfig(
            font_size_pt=13.0,
            bold=True,
            italic=False,
            all_caps=False,
            align="left",
            space_before_pt=10.0,
            space_after_pt=4.0,
            page_break_before=False,
        )
    )
    h3: HeadingStyleConfig = Field(
        default_factory=lambda: HeadingStyleConfig(
            font_size_pt=13.0,
            bold=True,
            italic=True,
            all_caps=False,
            align="left",
            space_before_pt=6.0,
            space_after_pt=3.0,
            page_break_before=False,
        )
    )

    # Map of raw paragraph index -> desired level (0=demote to normal, 1/2/3=Heading 1/2/3)
    heading_overrides: Dict[int, int] = Field(default_factory=dict)

    @field_validator("heading_overrides")
    @classmethod
    def check_override_levels(cls, v: Dict[int, int]) -> Dict[int, int]:
        for k, lvl in v.items():
            if lvl not in (0, 1, 2, 3):
                raise ValueError(f"Invalid heading override level {lvl} for para {k}")
        return v


class DetectedHeading(BaseModel):
    para_index: int
    text: str
    level: int
    source: Literal["existing", "detected"]
    confidence: Literal["high", "medium"] = "high"


class AnalyzeResponse(BaseModel):
    job_id: str
    filename: str
    paragraph_count: int
    table_count: int
    image_count: int
    has_cover_detected: bool
    suggested_cover_end_idx: Optional[int]
    cover_preview_snippet: str = ""
    has_existing_toc: bool
    headings: List[DetectedHeading]
    expires_in_seconds: int = 900


class FormatRequest(BaseModel):
    job_id: str
    config: FormatConfig


class CleanupStats(BaseModel):
    highlights_removed: int = 0
    colors_normalized: int = 0
    blank_paragraphs_removed: int = 0
    tables_fitted: int = 0
    figures_centered: int = 0
    captions_kept_with_next: int = 0
    toc_headings_applied: int = 0


class FormatResponse(BaseModel):
    job_id: str
    filename: str
    total_pages: int
    engine: str
    toc_updated: bool
    stats: CleanupStats
    page_urls: List[str]
    download_docx_url: str
    download_pdf_url: str
