export type AlignmentType = "justify" | "left" | "center" | "right";
export type PaperSizeType = "A4" | "Letter";
export type PageNumPosType = "footer_center" | "footer_right" | "header_right";

export interface HeadingStyleConfig {
  font_size_pt: number;
  bold: boolean;
  italic: boolean;
  all_caps: boolean;
  align: AlignmentType;
  space_before_pt: number;
  space_after_pt: number;
  page_break_before: boolean;
}

export interface FormatConfig {
  paper_size: PaperSizeType;
  margin_top_cm: number;
  margin_bottom_cm: number;
  margin_left_cm: number;
  margin_right_cm: number;

  font_name: string;
  font_size_pt: number;
  line_spacing: number;
  alignment: AlignmentType;
  first_line_indent_cm: number;
  space_before_pt: number;
  space_after_pt: number;

  enable_toc: boolean;
  toc_depth: number;
  toc_title: string;
  replace_existing_toc: boolean;
  enable_page_numbers: boolean;
  page_number_position: PageNumPosType;
  roman_front_matter: boolean;

  keep_cover_page: boolean;
  no_page_number_on_cover: boolean;
  cover_end_para_index: number | null;

  clean_highlight_and_color: boolean;
  clean_extra_blank_lines: boolean;
  clean_tables_fit_margins: boolean;
  clean_figures_and_captions: boolean;

  h1: HeadingStyleConfig;
  h2: HeadingStyleConfig;
  h3: HeadingStyleConfig;

  heading_overrides: Record<number, number>;
}

export interface DetectedHeading {
  para_index: number;
  text: string;
  level: number;
  source: "existing" | "detected";
  confidence: "high" | "medium";
}

export interface AnalyzeResponse {
  job_id: string;
  filename: string;
  paragraph_count: number;
  table_count: number;
  image_count: number;
  has_cover_detected: boolean;
  suggested_cover_end_idx: number | null;
  cover_preview_snippet: string;
  has_existing_toc: boolean;
  headings: DetectedHeading[];
  expires_in_seconds: number;
}

export interface CleanupStats {
  highlights_removed: number;
  colors_normalized: number;
  blank_paragraphs_removed: number;
  tables_fitted: number;
  figures_centered: number;
  captions_kept_with_next: number;
  toc_headings_applied: number;
}

export interface FormatResponse {
  job_id: string;
  filename: string;
  total_pages: number;
  engine: string;
  toc_updated: boolean;
  stats: CleanupStats;
  page_urls: string[];
  download_docx_url: string;
  download_pdf_url: string;
}

export interface PresetItem {
  id: string;
  name: string;
  subtitle: string;
  isCustom?: boolean;
  config: FormatConfig;
}
